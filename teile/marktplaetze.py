"""Marktplätze für (oft gebrauchte) Teile: Kleinanzeigen und eBay (offizielle Schnittstelle).

Liefert Einträge im gleichen Rohformat wie sitemap.produkt_lesen():
  titel, preis, waehrung, bild, lieferbar, marke, beschreibung, url  (+ gebraucht, land, ort)
"""
import json
import urllib.parse

from corvette.seiten import ebay as ebay_auto
from corvette.seiten import kleinanzeigen as ka
from corvette.seiten.werkzeug import abrufen

# Suchbegriffe (Kleinanzeigen-Pfad / eBay-Suche)
KA_SUCHEN = ["audi-s4-b8", "s4-b8", "b8-s4", "s4-8k", "audi-s4-3.0-tfsi", "s5-3.0-tfsi",
             "corvette-c5", "corvette-c6", "corvette-z06", "corvette"]
EBAY_SUCHEN = ["audi s4 b8", "audi s4 b8.5", "b8 s4", "audi s4 3.0 tfsi", "audi s4 8k",
               "corvette c5", "corvette c6", "corvette c7 z06", "corvette z06 lt4"]
# eBay-Kategorien "Auto-Ersatz- & Reparaturteile" (DE) / "Parts & Accessories" (US)
EBAY_MAERKTE = [("EBAY_DE", "131090", "DE"), ("EBAY_US", "6028", "US")]


def kleinanzeigen(melde=print) -> list:
    erg = {}
    for begriff in KA_SUCHEN:
        try:
            anzeigen = ka._alle_anzeigen("/s-autoteile-reifen/{seite}" + begriff + "/k0c223")
        except Exception as fehler:
            melde(f"    Kleinanzeigen '{begriff}': {fehler}")
            continue
        for a in anzeigen:
            if not a.get("preis"):
                continue
            erg[a["id"]] = {
                "titel": a["titel"], "preis": float(a["preis"]), "waehrung": "EUR", "bild": a.get("foto") or "",
                "lieferbar": True, "marke": "", "beschreibung": a.get("beschreibung") or "",
                "url": ka.BASIS + a["pfad"], "gebraucht": True, "ort": f"{a.get('plz', '')} {a.get('ort', '')}".strip(),
                "vb": a.get("vb", False),
            }
    return list(erg.values())


def ebay(melde=print) -> list:
    try:
        ebay_auto._zugang()
    except Exception:
        melde("    eBay: kein gültiger Schlüssel – übersprungen")
        return []
    erg = {}
    for markt, kategorie, land in EBAY_MAERKTE:
        for begriff in EBAY_SUCHEN:
            offset = 0
            while offset < 1000:
                url = "https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(
                    {"q": begriff, "category_ids": kategorie, "limit": 200, "offset": offset})
                try:
                    d = json.loads(abrufen(url, kopfzeilen={
                        "Authorization": "Bearer " + ebay_auto._token_holen(), "X-EBAY-C-MARKETPLACE-ID": markt,
                        "Accept": "application/json"}))
                except Exception as fehler:
                    melde(f"    eBay {markt} '{begriff}': {fehler}")
                    break
                treffer = d.get("itemSummaries") or []
                for t in treffer:
                    preis = t.get("price") or t.get("currentBidPrice") or {}
                    if not preis.get("value"):
                        continue
                    ort = t.get("itemLocation") or {}
                    zustand = (t.get("condition") or "").lower()
                    erg[t["itemId"]] = {
                        "titel": t.get("title") or "", "preis": float(preis["value"]), "waehrung": preis.get("currency") or "EUR",
                        "bild": (t.get("image") or {}).get("imageUrl") or "", "lieferbar": True, "marke": "",
                        "beschreibung": t.get("shortDescription") or "", "url": t.get("itemWebUrl") or "",
                        "gebraucht": not ("new" in zustand or "neu" in zustand),
                        "land": ort.get("country") or land, "ort": ", ".join(x for x in (ort.get("city"), ort.get("country")) if x),
                        "auktion": "AUCTION" in (t.get("buyingOptions") or []),
                    }
                offset += 200
                if not treffer or offset >= d.get("total", 0):
                    break
    return list(erg.values())
