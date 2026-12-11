"""Shops ohne Shopify (Magento, BigCommerce, WooCommerce, Shopware …).

Weg (für Suchmaschinen gedacht und erlaubt):
  1. Die Sitemap des Shops (aus robots.txt) listet alle Produktseiten.
  2. Wir nehmen nur Seiten, deren Adresse nach S4 B8 / 3.0 TFSI aussieht.
  3. Auf jeder dieser Seiten stehen die Produktdaten maschinenlesbar (JSON-LD "Product"):
     Name, Preis, Währung, Bild, lieferbar.
robots.txt wird für jede Seite beachtet.
"""
import gzip
import html as html_lib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

# Adresse sieht nach S4 B8 / B8.5 / 3.0 TFSI aus
URL_PASST = re.compile(r"b8|(?<![a-z])s4(?![0-9])|3-0-?t(?:fsi)?\b|3-0t|30-tfsi|30tfsi|3-0l-v6|ea837|8k-|cgxc|ccba|caka", re.I)
# Adresse sieht nach Corvette C5 / C6 / C7 (Z06) aus
URL_VETTE = re.compile(r"corvette|(?<![a-z0-9])c[567](?![0-9])|z06|(?<![a-z0-9])ls[1-9](?![0-9])|(?<![a-z0-9])lt4(?![0-9])", re.I)
URL_MUSTER = {"s4": URL_PASST, "vette": URL_VETTE,
              "beide": re.compile(URL_PASST.pattern + "|" + URL_VETTE.pattern, re.I)}
URL_NEIN = re.compile(r"b9|b10|bmw|porsche|mercedes|/blog|/news|/category|/brand|/tag/|/kategorie|\.(?:jpg|png|pdf)$", re.I)


class Gesperrt(Exception):
    pass


def _hole(url: str, roh: bool = False, max_bytes: int = 8_000_000):
    anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(anfrage, timeout=30) as r:
        daten = r.read(max_bytes)
        if r.headers.get("Content-Encoding") == "gzip" or url.endswith(".gz"):
            try:
                daten = gzip.decompress(daten)
            except OSError:
                pass
    text = daten.decode("utf-8", "replace")
    if "Verifying your connection" in text[:3000] or "cf-chl-" in text[:8000] or "captcha" in text[:3000].lower():
        raise Gesperrt("Shop zeigt eine Bot-Prüfung")
    return text


def robots(host: str):
    r = urllib.robotparser.RobotFileParser()
    try:
        text = _hole(f"https://{host}/robots.txt")
    except Exception:
        text = ""
    r.parse(text.splitlines())
    karten = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", text) or [f"https://{host}/sitemap.xml"]
    karten = [k if k.startswith("http") else f"https://{host}/{k.lstrip('/')}" for k in karten]
    return r, karten


def produkt_adressen(host: str, max_karten: int = 40, max_sekunden: int = 150, melde=print, fokus: str = "s4") -> list:
    """Alle passenden Produkt-Adressen aus den Sitemaps."""
    regeln, karten = robots(host)
    muster = URL_MUSTER[fokus]
    offen, gesehen, adressen, beginn = list(karten), set(), [], time.time()
    while offen and len(gesehen) < max_karten and time.time() - beginn < max_sekunden:
        k = offen.pop(0)
        if k in gesehen:
            continue
        gesehen.add(k)
        try:
            xml = _hole(k)
        except Gesperrt:
            raise
        except Exception:
            continue
        locs = [html_lib.unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)]
        if "<sitemapindex" in xml:
            # Unter-Sitemaps: Produkt-Sitemaps zuerst, Bilder/Blog/Kategorien weglassen
            unter = [u for u in locs if re.search(r"product|produkt|artikel|item", u, re.I)
                     or not re.search(r"image|blog|post|categor|cms|pages?[_.\-]|brand|tag|video|store|news", u, re.I)]
            unter.sort(key=lambda u: 0 if re.search(r"product|produkt|artikel|item", u, re.I) else 1)
            offen += unter
        else:
            adressen += [u for u in locs if muster.search(u.split("?")[0].rsplit("/", 2)[-2] + "/" + u.split("?")[0].rsplit("/", 1)[-1])
                         and not URL_NEIN.search(u) and regeln.can_fetch("*", u)]
    # zuerst Adressen mit "b8" (am sichersten), dann 3.0T, dann der Rest
    adressen = list(dict.fromkeys(adressen))
    adressen.sort(key=lambda u: 0 if re.search(r"b8|(?<![a-z0-9])c[56](?![0-9])|z06", u, re.I)
                  else 1 if re.search(r"3-0|30-?tfsi|ea837|corvette", u, re.I) else 2)
    return adressen


def _jsonld_produkt(html: str):
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            d = json.loads(block.strip())
        except Exception:
            try:
                d = json.loads(re.sub(r"[\x00-\x1f]", " ", block.strip()))
            except Exception:
                continue
        kandidaten = d if isinstance(d, list) else d.get("@graph", [d]) if isinstance(d, dict) else []
        for x in kandidaten:
            if isinstance(x, dict) and ("Product" in (x.get("@type") if isinstance(x.get("@type"), list) else [x.get("@type")])
                                        or x.get("@type") == "ProductGroup"):
                return x
    return None


def _meta(h: str, *namen):
    for n in namen:
        m = re.search(r'<meta[^>]+(?:property|itemprop|name)=["\']' + re.escape(n) + r'["\'][^>]*content=["\']([^"\']*)', h, re.I) or \
            re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:property|itemprop|name)=["\']' + re.escape(n) + r'["\']', h, re.I)
        if m and m.group(1).strip():
            return html_lib.unescape(m.group(1).strip())
    m = re.search(r'itemprop=["\']' + re.escape(namen[-1]) + r'["\'][^>]*content=["\']([^"\']+)', h, re.I)
    return html_lib.unescape(m.group(1)) if m else ""


def _meta_produkt(h: str):
    """Ersatz, wenn die Seite kein JSON-LD hat: Open-Graph-/Microdata-Angaben."""
    preis = _meta(h, "product:price:amount", "og:price:amount", "price")
    titel = _meta(h, "og:title", "name")
    if not preis or not titel:
        return None
    return {"name": titel, "description": _meta(h, "og:description", "description"),
            "image": _meta(h, "og:image"),
            "offers": {"price": preis, "priceCurrency": _meta(h, "product:price:currency", "og:price:currency", "priceCurrency")}}


def produkt_lesen(url: str) -> dict | None:
    """Produktdaten einer Seite (Name, Preis, Währung, Bild, lieferbar, Beschreibung)."""
    h = _hole(url)
    p = _jsonld_produkt(h) or _meta_produkt(h)
    if not p:
        return None
    angebote = p.get("offers") or (p.get("hasVariant") or [{}])[0].get("offers") or {}
    if isinstance(angebote, list):
        angebote = angebote[0] if angebote else {}
    preis = angebote.get("price") or angebote.get("lowPrice")
    if isinstance(angebote.get("priceSpecification"), dict) and not preis:
        preis = angebote["priceSpecification"].get("price")
    try:
        preis = float(str(preis).replace(",", "."))
    except (TypeError, ValueError):
        return None
    bild = p.get("image")
    if isinstance(bild, list):
        bild = bild[0] if bild else ""
    if isinstance(bild, dict):
        bild = bild.get("url") or ""
    if not bild:
        m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', h) or \
            re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image', h)
        bild = html_lib.unescape(m.group(1)) if m else ""
    marke = p.get("brand")
    if isinstance(marke, dict):
        marke = marke.get("name")
    beschreibung = str(p.get("description") or "")
    if beschreibung.count("%20") > 3:   # manche Shops liefern den Text URL-kodiert
        beschreibung = urllib.parse.unquote(beschreibung)
    beschreibung = html_lib.unescape(re.sub(r"<[^>]+>", " ", beschreibung))
    return {
        "titel": html_lib.unescape(str(p.get("name") or "")).strip(),
        "preis": preis,
        "waehrung": angebote.get("priceCurrency") or "",
        "bild": bild or "",
        "lieferbar": "OutOfStock" not in str(angebote.get("availability") or ""),
        "marke": str(marke or "").strip(),
        "beschreibung": " ".join(beschreibung.split()),
        "url": url,
    }


def katalog(host: str, max_seiten: int = 300, pause: float = 0.8, max_sekunden: int = 900, melde=print,
            fokus: str = "s4") -> list:
    beginn = time.time()
    adressen = produkt_adressen(host, melde=melde, fokus=fokus)
    if len(adressen) > max_seiten:
        melde(f"    {host}: {len(adressen)} passende Adressen – nur die ersten {max_seiten}")
        adressen = adressen[:max_seiten]
    produkte, fehler = [], 0
    for u in adressen:
        if time.time() - beginn > max_sekunden:
            melde(f"    {host}: Zeitlimit – {len(produkte)} Produkte gelesen")
            break
        try:
            p = produkt_lesen(u)
            if p and p["titel"]:
                produkte.append(p)
        except Gesperrt:
            raise
        except urllib.error.HTTPError as e:
            fehler += 1
            if e.code in (403, 429):
                melde(f"    {host}: Shop bremst (HTTP {e.code}) – höre auf")
                break
        except Exception:
            fehler += 1
        time.sleep(pause)
    return produkte
