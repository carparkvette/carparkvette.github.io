"""Shops auf Shopify-Basis: der Shop stellt seinen Katalog unter /products.json bereit
(öffentlich, in robots.txt nicht gesperrt). Wir laden ihn seitenweise mit kurzer Pause."""
import json
import re
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


class Gesperrt(Exception):
    pass


def _hole(url: str) -> str:
    anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,text/html"})
    with urllib.request.urlopen(anfrage, timeout=40) as r:
        text = r.read().decode("utf-8", "replace")
    if "Verifying your connection" in text[:3000]:
        # Shop prüft gerade auf Programme -> nicht umgehen, abbrechen
        raise Gesperrt("Shop zeigt eine Bot-Prüfung")
    return text


def waehrung(domain: str, vorgabe: str = "USD") -> str:
    try:
        h = _hole(f"https://{domain}/")
    except Exception:
        return vorgabe
    return waehrung_aus(h, vorgabe)


def waehrung_aus(h: str, vorgabe: str = "USD") -> str:
    """Grundwährung des Shops aus dem HTML der Startseite."""
    m = re.search(r'"shop_currency"\s*:\s*"([A-Z]{3})"', h)
    if m:
        return m.group(1)
    m = re.search(r'Shopify\.currency\s*=\s*\{"active":"([A-Z]{3})","rate":"([\d.]+)"', h)
    if m and m.group(2) in ("1.0", "1"):
        return m.group(1)
    return vorgabe


def katalog(domain: str, max_seiten: int = 60, melde=print):
    """Alle Produkte des Shops (Liste der Shopify-Produkt-Dicts)."""
    alle = []
    for seite in range(1, max_seiten + 1):
        try:
            j = json.loads(_hole(f"https://{domain}/products.json?limit=250&page={seite}"))
        except urllib.error.HTTPError as e:
            try:
                if e.code != 429:
                    raise
                time.sleep(20)   # zu schnell -> kurz warten, einmal nochmal
                j = json.loads(_hole(f"https://{domain}/products.json?limit=250&page={seite}"))
            except urllib.error.HTTPError as e2:
                if seite > 1:   # bisher Geladenes behalten
                    melde(f"    Hinweis: {domain} liefert nur die ersten {len(alle)} Produkte (HTTP {e2.code})")
                    break
                raise
        teil = j.get("products") or []
        alle += teil
        if len(teil) < 250:
            break
        time.sleep(0.7)
    else:
        melde(f"    Hinweis: {domain} hat mehr als {max_seiten * 250} Produkte – nur die ersten geladen")
    return alle
