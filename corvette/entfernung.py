"""Entfernung (Luftlinie) vom Auto zu deinem Standort.

Fehlen einer Seite die Koordinaten, wird der Ort einmalig bei OpenStreetMap
(Nominatim, kostenlos) nachgeschlagen und in der Datenbank gemerkt.
Nominatim erlaubt höchstens 1 Anfrage pro Sekunde – daran halten wir uns.
"""
import json
import math
import urllib.parse

from . import datenbank
from .einstellungen import HEIMAT_LAT, HEIMAT_LON
from .fahrzeug import LAENDER
from .seiten.werkzeug import PROGRAMM_KENNUNG, SeitenFehler, abrufen

LAND_CODE = {name: code for code, name in LAENDER.items()}


def luftlinie_km(lat, lon) -> int | None:
    if lat is None or lon is None or HEIMAT_LAT is None:
        return None
    r = 6371
    p1, p2 = math.radians(HEIMAT_LAT), math.radians(lat)
    dp, dl = p2 - p1, math.radians(lon - HEIMAT_LON)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)))


def _nachschlagen(land_code: str, plz: str, ort: str):
    anfragen = []
    if plz:
        anfragen.append({"postalcode": plz, "countrycodes": land_code.lower()})
    if ort:
        anfragen.append({"q": ort, "countrycodes": land_code.lower()})
    for parameter in anfragen:
        parameter.update({"format": "json", "limit": 1})
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(parameter)
        try:
            antwort = json.loads(abrufen(url, pause=1.1, versuche=2, zeitlimit=30,
                                         kennung=PROGRAMM_KENNUNG))
        except (SeitenFehler, ValueError):
            continue
        if antwort:
            return float(antwort[0]["lat"]), float(antwort[0]["lon"])
    return None


def koordinaten_ergaenzen(db, melde=print):
    offen = datenbank.ohne_koordinaten(db)
    if not offen:
        return
    melde(f"\nSuche Koordinaten für {len(offen)} Standorte (für die Entfernungsangabe) ...")
    for z in offen:
        code = LAND_CODE.get(z["land"])
        if not code or not (z["plz"] or z["standort"]):
            continue
        schluessel = f"{code}|{z['plz'] or ''}|{z['standort'] or ''}"
        treffer = datenbank.ort_holen(db, schluessel)
        if treffer is None:
            gefunden = _nachschlagen(code, z["plz"], z["standort"])
            treffer = gefunden or (None, None)
            datenbank.ort_merken(db, schluessel, *treffer)
        if treffer[0] is not None:
            datenbank.koordinaten_setzen(db, z["schluessel"], *treffer)
    db.commit()
