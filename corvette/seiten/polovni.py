"""Seiten-Modul für PolovniAutomobili.com (Serbien).

Die Suchseite enthält die Ergebnisse im Next.js-Datenblock (pageProps.searchResults),
25 pro Seite, weitere Seiten über &page=N.
"""
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, json_aus_skript

NAME = "Polovni Automobili"
KUERZEL = "polovni"
FREITEXT = True   # bei BMW: je eine Suche für 535 und 540
def _basis():
    return f"https://www.polovniautomobili.com/auto-oglasi/pretraga?brand={profile.F('marke')}&model%5B%5D={profile.F('modell')}"


def suchen(melde=print):
    funde, gesamt = {}, 0
    for seite in range(1, 20):
        daten = json_aus_skript(abrufen(_basis() + (f"&page={seite}" if seite > 1 else "")))
        sr = daten["props"]["pageProps"].get("searchResults") or {}
        gesamt = sr.get("totalItems") or 0
        for r in sr.get("results") or []:
            funde[str(r["id"])] = _umwandeln(r)
        if seite >= (sr.get("pageCount") or 1):
            break
    melde(f"  {len(funde)} von {gesamt} Anzeigen gelesen")
    return [fz for fz in funde.values() if fz]


def _umwandeln(r: dict):
    titel = r.get("title") or ""
    slug = re.sub(r"[^a-z0-9]+", "-", titel.lower()).strip("-")
    getr = (r.get("gearBox") or "").lower()
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=r["id"], titel=titel,
        link=f"https://www.polovniautomobili.com/auto-oglasi/{r['id']}/{slug}",
        land_code="RS", preis=r.get("price"), waehrung="EUR", km=r.get("mileage"),
        ort=r.get("city") or "", erstzulassung=str(r.get("year") or ""),
        modell=f"{r.get('brand', '')} {r.get('model', '')}",
        beschreibung=" ".join(x for x in [r.get("chassis") or ""] + (r.get("tags") or []) if x),
        fotos=[r["imageMain"]] if r.get("imageMain") else [],
        verkaeufer=r.get("sellerName") or ("Händler" if r.get("dealer") else "Privat"),
        ps=r.get("horsePower"),
        hubraum=round(r["engineVolume"] / 1000, 1) if r.get("engineVolume") else None,
        getriebe="Automatik" if "autom" in getr else ("Schaltgetriebe" if "manu" in getr else ""),
    )
