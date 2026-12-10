"""Seiten-Modul für Autobazar.eu (Slowakei, auch Inserate aus Tschechien/Ungarn).

Die Suchseite enthält die Inserate als JSON-Objekte direkt im Seitencode
(erkennbar am Feld "finalPrice"), 20 pro Seite, weitere Seiten über ?page=N.
"""
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, objekte_mit

NAME = "Autobazar.eu"
KUERZEL = "autobazar"
def _basis():
    return f"https://www.autobazar.eu/vysledky/osobne-vozidla/{profile.F('marke')}/{profile.F('modell')}/"
LAND = {"Slovensko": "SK", "Česko": "CZ", "Česká republika": "CZ", "Maďarsko": "HU",
        "Rakúsko": "AT", "Nemecko": "DE", "Poľsko": "PL"}


def suchen(melde=print):
    funde, gesamt = {}, None
    for seite in range(1, 20):
        html = abrufen(_basis() + (f"?page={seite}" if seite > 1 else ""))
        if gesamt is None:
            m = re.search(r"(\d+)\s+inzerátov", html)
            gesamt = int(m.group(1)) if m else None
        inserate = [o for o in objekte_mit(html, "id") if "finalPrice" in o and o.get("title")]
        neu = [o for o in inserate if o["id"] not in funde]
        for o in neu:
            funde[o["id"]] = _umwandeln(o)
        if not neu or (gesamt and len(funde) >= gesamt):
            break
    if not funde and gesamt:
        raise SeitenFehler("Autobazar: keine Inserate im Seitencode – wurde die Seite umgebaut?")
    melde(f"  {len(funde)} von {gesamt or '?'} Corvette-Anzeigen gelesen")
    return [fz for fz in funde.values() if fz]


def _umwandeln(o: dict):
    ort = o.get("location") or {}
    obere = ort.get("parentNames") or []
    land = next((LAND[x] for x in obere if x in LAND), "SK")
    nutzer = o.get("user") or {}
    foto = ((o.get("image") or {}).get("previewUrls") or {}).get("record_preview") or ""
    getr = (o.get("gearboxValue") or "").lower()
    ausst = o.get("carEquipmentValue") or ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=o["id"], titel=o.get("title") or "",
        link=f"https://www.autobazar.eu/detail/{o.get('sefName') or 'x'}/{o['id']}/",
        land_code=land, preis=o.get("finalPrice") or o.get("price"), waehrung="EUR",
        km=o.get("mileage"), ort=", ".join(x for x in [ort.get("name")] + obere[:1] if x),
        plz=nutzer.get("zip") or "", erstzulassung=str(o.get("yearValue") or ""),
        modell=f"{o.get('brandValue', '')} {o.get('carModelValue', '')}",
        beschreibung=" ".join(x for x in (o.get("bodyworkValue"), ausst) if x),
        fotos=[foto] if foto else [], verkaeufer=nutzer.get("displayName") or "",
        vin=o.get("vin") or "", ps=round(o["enginePower"] * 1.36) if o.get("enginePower") else None,
        getriebe="Automatik" if "autom" in getr else ("Schaltgetriebe" if "manu" in getr else ""),
    )
