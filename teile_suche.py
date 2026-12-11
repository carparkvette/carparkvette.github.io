"""Teile-Finder Audi S4 B8 / B8.5 und Corvette C5 / C6 / C7 Z06.

Lädt die Kataloge vieler Tuning-Shops, behält nur Teile, die auf den S4 B8 / B8.5
oder eine der Corvettes passen, sortiert sie in Kategorien, liest Aktionen/Rabattcodes und baut teile.html.

Aufruf:  python teile_suche.py              (alle Shops)
         python teile_suche.py --aus-cache  (gespeicherte Kataloge neu auswerten)
         python teile_suche.py --nur-seite  (nur Seite aus daten/teile.json bauen)
         python teile_suche.py --nur 034,usp (nur diese Shops, Kürzel = Anfang der Domain)
"""
import concurrent.futures as cf
import html as html_lib
import json
import re
import sys
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

from corvette.waehrung import in_euro
from teile import aktionen, kategorien, marktplaetze, passform, passform_vette, seite, shopify, sitemap

ORDNER = Path(__file__).parent
DATEN = ORDNER / "daten" / "teile.json"
ROH = ORDNER / "daten" / "teile_roh"   # Shop-Kataloge (zum Neu-Auswerten ohne erneutes Laden)

# (Domain, Name, Land, Art, Grenze[, Fokus])   Fokus (nur Sitemap-Shops): "s4" (Standard), "vette", "beide"
#                                    Art: shopify = /products.json (Grenze = Seiten à 250)
#                                           sitemap = Sitemap + Produktseiten (Grenze = max. Produktseiten)
SHOPS = [
    # --- USA: Audi/VW-Tuning ---
    ("jackalmotorsports.com", "Jackal Motorsports", "US", "shopify", 20),
    ("www.awe-tuning.com", "AWE Tuning", "US", "shopify", 20),
    ("www.awe-tuning.co.uk", "AWE Tuning (UK/EU)", "UK", "shopify", 20),
    ("performancebyie.com", "Integrated Engineering", "US", "shopify", 20),
    ("blackforestindustries.com", "Black Forest Industries", "US", "shopify", 80),
    ("www.kiesmotorsports.com", "Kies Motorsports", "US", "shopify", 60),
    ("www.shopdap.com", "Deutsche Auto Parts", "US", "shopify", 120),
    ("neuspeed.com", "NEUSPEED", "US", "shopify", 20),
    ("www.034motorsport.com", "034Motorsport", "US", "sitemap", 400),
    ("jhmotorsports.com", "JHM", "US", "sitemap", 300),
    ("modbargains.com", "ModBargains", "US", "sitemap", 600, "beide"),
    ("www.achtuning.com", "ACHTuning", "US", "sitemap", 300),
    ("www.awesomegti.com", "Awesome GTI", "UK", "sitemap", 300),
    ("www.maperformance.com", "MAPerformance", "US", "shopify", 80),
    # --- Carbon ---
    ("maxtondesign.com", "Maxton Design", "PL", "shopify", 60),
    ("karbelcarbon.com", "Karbel Carbon", "US", "shopify", 20),
    ("autotecknic.com", "AutoTecknic", "US", "shopify", 40),
    ("www.eventuri.net", "Eventuri", "UK", "sitemap", 150, "beide"),
    # --- Auspuff ---
    ("www.milltekcorp.com", "Milltek (USA)", "US", "sitemap", 400, "beide"),
    ("www.supersprint.com", "Supersprint", "IT", "sitemap", 400, "beide"),
    ("www.armytrix.com", "Armytrix", "TW", "sitemap", 250, "beide"),
    # --- Motor, Kühlung, Antrieb ---
    ("csfrace.com", "CSF Racing", "US", "shopify", 20),
    ("www.mishimoto.com", "Mishimoto", "US", "sitemap", 350, "beide"),
    ("southbendclutch.com", "South Bend Clutch", "US", "shopify", 20),
    ("www.forgemotorsport.com", "Forge Motorsport", "US", "sitemap", 200),
    ("bulletproofautomotive.com", "Bulletproof Automotive", "UK", "sitemap", 200),
    ("www.eurodyne.ca", "Eurodyne", "CA", "sitemap", 100),
    # --- Fahrwerk & Bremsen ---
    ("hg-motorsport.de", "HG Motorsport", "DE", "sitemap", 200),
    ("www.wagner-tuning.com", "Wagner Tuning", "DE", "sitemap", 200),
    # --- Audi: weitere Tuner (neu 12/2026) ---
    ("www.urotuning.com", "UroTuning", "US", "shopify", 80),
    ("www.revozport.com", "Revozport", "HK", "shopify", 20),
    ("burgertuning.com", "Burger Motorsports", "US", "shopify", 20),
    ("www.vorsteiner.com", "Vorsteiner", "US", "shopify", 20),
    # --- Corvette C5 / C6 / C7 Z06 ---
    ("www.mamotorworks.com", "Mid America Motorworks", "US", "shopify", 80),
    ("www.westcoastcorvette.com", "West Coast Corvette", "US", "shopify", 20),
    ("www.corsaperformance.com", "Corsa Performance", "US", "shopify", 20),
    ("www.americanracingheaders.com", "American Racing Headers", "US", "shopify", 20),
    ("www.speedinc.com", "Speed Inc", "US", "shopify", 20),
    ("www.corvettecentral.com", "Corvette Central", "US", "sitemap", 400, "vette"),
    ("www.lingenfelter.com", "Lingenfelter", "US", "sitemap", 300, "vette"),
    ("www.rpidesigns.com", "RPIDesigns", "US", "sitemap", 300, "vette"),
    ("www.rallysportdirect.com", "RallySport Direct", "US", "shopify", 60, "beide"),
    ("www.redline360.com", "Redline360", "US", "shopify", 60, "beide"),
    # --- Marktplätze (oft gebraucht) ---
    ("kleinanzeigen.de", "Kleinanzeigen", "DE", "kleinanzeigen", 0),
    ("ebay", "eBay", "DE", "ebay", 0),
    # --- Felgen (Lochkreis 5x112 passt auf den S4 – Einpresstiefe prüfen) ---
    ("kanseiwheels.com", "Kansei Wheels", "US", "shopify", 20),
    ("fifteen52.com", "fifteen52", "US", "shopify", 20),
]
EU = {"DE", "AT", "NL", "BE", "PL", "CZ", "FR", "IT", "ES", "DK", "SE", "FI", "PT", "IE", "LU", "SK", "SI", "HU",
      "RO", "BG", "HR", "LT", "LV", "EE", "GR"}
STANDARD_WAEHRUNG = {"US": "USD", "UK": "GBP", "CA": "CAD", "HK": "USD", "TW": "USD"}


def _text(html: str) -> str:
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", html or "")).split())


def _teil(titel, typ, tags, beschreibung, *, id_, shop, land, link, bild, preis, waehrung, alt, lieferbar,
          varianten, marke, neu, url_text="", gebraucht=None, ort="", extra=None):
    kat = kategorien.kategorie(titel, typ, tags)
    pf = passform.pruefen(titel, tags + ([url_text] if url_text else []), typ, beschreibung,
                          motorteil=kat in passform.MOTOR_KATEGORIEN)
    if not pf and kat == "Felgen & Räder" and re.search(r"5\s?x\s?112", f"{titel} {' '.join(tags)} {beschreibung[:3000]}", re.I) \
            and not re.search(r"\bbmw\b|mercedes|\bvw\b|golf|porsche|\bmini\b|supra|toyota|\bg8[0-7]\b|\bm[2-8]\b|huracan|lamborghini|tesla|\blug nuts?\b|radmutter", titel, re.I):
        # Felge mit Audi-Lochkreis 5x112 – passt grundsätzlich, Einpresstiefe/Größe prüfen
        pf = {"passt": "rad", "vfl": True, "fl": True, "karosse": "", "grund": "Lochkreis 5x112 wie beim S4 – Größe/Einpresstiefe prüfen"}
    pv = passform_vette.pruefen(titel, tags + ([url_text] if url_text else []), typ, beschreibung)
    if pf and pv and pf["passt"] != "s4":
        pf = None   # Corvette-Teil mit "3.0"/5x112 im Text – nicht für den S4
    if not (pf or pv) or not preis or preis <= 1:
        return None
    if not pf:
        pf = {"passt": "vette" if pv["genau"] else "vmotor", "vfl": False, "fl": False, "karosse": "", "grund": pv["grund"]}
    hin = kategorien.hinweise(titel, beschreibung)
    if gebraucht is not None:
        hin["gebraucht"] = gebraucht
    euro = in_euro(preis, waehrung)
    return {
        "id": id_, "t": titel.strip(), "s": shop, "la": land, "l": link, "img": bild,
        "p": preis, "w": waehrung, "e": round(euro) if euro else None,
        "alt": alt if alt and alt > preis else None, "v": lieferbar, "n": varianten,
        "k": kat, "m": marke, "typ": typ,
        "pa": pf["passt"], "vfl": pf["vfl"], "fl": pf["fl"], "ka": pf["karosse"], "pg": pf["grund"],
        **{f: 1 for f in (pv["fz"] if pv else [])},
        "ca": hin["carbon"], "abe": hin["abe"], "renn": hin["renn"], "geb": hin["gebraucht"],
        "eu": land in EU, "b": (urllib.parse.unquote(beschreibung) if beschreibung.count("%20") > 3 else beschreibung)[:260], "neu": neu, "o": ort, **(extra or {}),
    }


def aus_shopify(p, domain, shop, land, waehrung):
    tags = p.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    varianten = p.get("variants") or []
    lieferbar = [v for v in varianten if v.get("available")]
    basis = lieferbar or varianten
    preise = [float(v["price"]) for v in basis if v.get("price") not in (None, "")]
    if not preise:
        return None
    v0 = min(basis, key=lambda v: float(v.get("price") or 1e9))
    bilder = p.get("images") or []
    bild = (bilder[0]["src"] + ("&" if "?" in bilder[0]["src"] else "?") + "width=500") if bilder else ""
    return _teil(p["title"], p.get("product_type") or "", tags, _text(p.get("body_html")),
                 id_=f"{domain}:{p['id']}", shop=shop, land=land, link=f"https://{domain}/products/{p['handle']}",
                 bild=bild, preis=min(preise), waehrung=waehrung,
                 alt=float(v0["compare_at_price"]) if v0.get("compare_at_price") else None,
                 lieferbar=bool(lieferbar), varianten=len(varianten), marke=(p.get("vendor") or "").strip(),
                 neu=(p.get("published_at") or p.get("created_at") or "")[:10])


def aus_seite(p, domain, shop, land):
    slug = p["url"].split("?")[0].rstrip("/").rsplit("/", 1)[-1].replace("-", " ").replace(".html", "")
    land = p.get("land") or land
    extra = {k: 1 for k in ("vb", "auktion") if p.get(k)}
    return _teil(p["titel"], "", [], p["beschreibung"], id_=f"{domain}:{p['url']}", shop=shop, land=land,
                 link=p["url"], bild=p["bild"], preis=p["preis"],
                 waehrung=p["waehrung"] or STANDARD_WAEHRUNG.get(land, "EUR"), alt=None,
                 lieferbar=p["lieferbar"], varianten=1, marke=p["marke"], neu="", url_text=slug,
                 gebraucht=p.get("gebraucht"), ort=p.get("ort", ""), extra=extra)


def shop_laden(eintrag, cache=False):
    domain, name, land, art, grenze, *rest = eintrag
    fokus = rest[0] if rest else "s4"
    t, roh = time.time(), ROH / f"{domain}.json"
    meldungen = []
    try:
        if (cache or "--aus-cache" in sys.argv) and roh.exists():
            gespeichert = json.loads(roh.read_text(encoding="utf-8"))
            if isinstance(gespeichert, list):   # altes Format [Währung, Produkte]
                gespeichert = {"art": "shopify", "w": gespeichert[0], "akt": [], "produkte": gespeichert[1]}
        elif cache:
            return name, land, [], [], "nicht geladen", []
        elif art in ("kleinanzeigen", "ebay"):
            produkte = marktplaetze.kleinanzeigen(meldungen.append) if art == "kleinanzeigen" else marktplaetze.ebay(meldungen.append)
            gespeichert = {"art": art, "akt": [], "produkte": produkte}
            ROH.mkdir(parents=True, exist_ok=True)
            roh.write_text(json.dumps(gespeichert, ensure_ascii=False), encoding="utf-8")
        else:
            # Startseite: Währung (Shopify) und Aktionen/Rabattcodes
            try:
                start = shopify._hole(f"https://{domain}/")
            except Exception:
                start = ""
            akt = aktionen.lesen(start) if start else []
            if art == "shopify":
                w = shopify.waehrung_aus(start, STANDARD_WAEHRUNG.get(land, "EUR"))
                gespeichert = {"art": art, "w": w, "akt": akt, "produkte": shopify.katalog(domain, grenze, melde=meldungen.append)}
            else:
                gespeichert = {"art": art, "akt": akt, "produkte": sitemap.katalog(domain, grenze, melde=meldungen.append, fokus=fokus)}
            ROH.mkdir(parents=True, exist_ok=True)
            roh.write_text(json.dumps(gespeichert, ensure_ascii=False), encoding="utf-8")
    except Exception as fehler:
        return name, land, [], [], f"FEHLER {str(fehler)[:120]}", meldungen
    if art == "shopify":
        teile = [x for x in (aus_shopify(p, domain, name, land, gespeichert["w"]) for p in gespeichert["produkte"]) if x]
    else:
        teile = [x for x in (aus_seite(p, domain, name, land) for p in gespeichert["produkte"]) if x]
    akt = gespeichert.get("akt") or []
    for x in teile:
        if akt:
            x["ak"] = 1
    return name, land, teile, akt, f"{len(gespeichert['produkte'])} Produkte, {len(teile)} passen ({time.time() - t:.0f}s)", meldungen


def suchen():
    # --nur: nur diese Shops neu laden, die anderen aus dem Zwischenspeicher
    nur = sys.argv[sys.argv.index("--nur") + 1].split(",") if "--nur" in sys.argv else None
    def cache(s):
        return bool(nur) and not any(s[0].removeprefix("www.").startswith(n) for n in nur)
    teile, stand, aktion = [], [], {}
    with cf.ThreadPoolExecutor(12) as ex:
        for name, land, gefunden, akt, info, meld in ex.map(lambda s: shop_laden(s, cache(s)), SHOPS):
            print(f"  {name}: {info}", flush=True)
            for m in meld:
                print(f"    {m}")
            teile += gefunden
            if akt:
                aktion[name] = akt
            stand.append({"s": name, "ok": not info.startswith("FEHLER"), "n": len(gefunden), "la": land, "info": info})
    # doppelte Einträge (gleiche Adresse) entfernen
    teile = list({t["l"]: t for t in teile}.values())
    DATEN.parent.mkdir(exist_ok=True)
    DATEN.write_text(json.dumps({"zeit": datetime.now().strftime("%d.%m.%Y %H:%M"), "teile": teile, "shops": stand,
                                 "aktionen": aktion}, ensure_ascii=False), encoding="utf-8")


def main():
    if "--nur-seite" not in sys.argv:
        suchen()
    d = json.loads(DATEN.read_text(encoding="utf-8"))
    datei = seite.bauen(d, ORDNER / "teile.html")
    print(f"Fertig: {len(d['teile'])} Teile -> {datei}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
