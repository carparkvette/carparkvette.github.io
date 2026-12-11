"""Seiten-Modul für willhaben.at (Österreich).

Die Suchseite enthält alle Daten eingebettet (Next.js): Titel, Baujahr, km, Preis,
PLZ/Ort, Leistung, Hubraum, alle Fotos, Zustand ("Unfallfahrzeug", "defekt" ...).
"""
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, json_aus_skript

NAME = "willhaben"
KUERZEL = "willhaben"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i
BASIS = "https://www.willhaben.at"
FOTO_BASIS = "https://cache.willhaben.at/mmo/"
PRO_SEITE = 100


def suchen(melde=print):
    funde, gelesen, gesamt = {}, 0, None
    for seite in range(1, 30):
        p = {"keyword": profile.F("modell"), "rows": PRO_SEITE, "page": seite}
        url = f"{BASIS}/iad/gebrauchtwagen/auto/gebrauchtwagenboerse?" + urllib.parse.urlencode(p)
        ergebnis = json_aus_skript(abrufen(url))["props"]["pageProps"].get("searchResult")
        if not ergebnis:
            raise SeitenFehler("willhaben: keine Suchergebnisse im Seitencode")
        gesamt = ergebnis.get("rowsFound", 0)
        anzeigen = (ergebnis.get("advertSummaryList") or {}).get("advertSummary") or []
        gelesen += len(anzeigen)
        for a in anzeigen:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        if not anzeigen or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen mit 'corvette' gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"willhaben: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _umwandeln(a: dict):
    at = {x["name"]: x["values"][0] for x in (a.get("attributes") or {}).get("attribute", []) if x.get("values")}
    fotos = [FOTO_BASIS + p for p in (at.get("ALL_IMAGE_URLS") or "").split(";") if p]
    kw = at.get("ENGINE/EFFECT")
    ccm = at.get("ENGINEVOLUME")
    zustand_text = at.get("CONDITION_RESOLVED") or ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=at.get("HEADING") or a.get("description") or "",
        link=f"{BASIS}/iad/" + (at.get("SEO_URL") or f"object?adId={a['id']}"),
        land_code="AT", preis=at.get("PRICE"), waehrung="EUR", km=at.get("MILEAGE"),
        ort=at.get("LOCATION") or "", plz=at.get("POSTCODE") or "",
        erstzulassung=at.get("YEAR_MODEL") or "", fotos=fotos,
        verkaeufer="Privat" if at.get("ISPRIVATE") == "1" else (at.get("ORGNAME") or "Händler"),
        ps=round(int(kw) * 1.36) if kw and kw.isdigit() else None,
        hubraum=round(int(ccm) / 1000, 1) if ccm and ccm.isdigit() else None,
        getriebe=at.get("TRANSMISSION_RESOLVED") or "", online_seit=at.get("PUBLISHED_String"),
        schaden=zustand_text if zustand_text.lower() not in ("gebraucht", "neu", "tageszulassung", "vorführwagen", "") else "",
    )
