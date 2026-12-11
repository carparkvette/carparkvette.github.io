"""Seiten-Modul für CustoJusto.pt (Portugal, Kleinanzeigen – Rubrik Autos).

Suche /portugal/carros-usados/<marke>?q=<modell>; Treffer im Block __NEXT_DATA__ (pageProps.listItems).
Eine Seite zeigt bis zu 40 Anzeigen – für unsere Modelle reicht das.
"""
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, json_aus_skript, zahl_aus_text

NAME = "CustoJusto (Portugal)"
KUERZEL = "custojusto"
FREITEXT = True


def suchen(melde=print):
    funde, gelesen = {}, 0
    for wort in [profile.F("modell")]:   # Suchwörter (BMW: 535i …) setzt main.py nacheinander
        p = json_aus_skript(abrufen(f"https://www.custojusto.pt/portugal/carros-usados/{profile.F('marke')}?"
                                    + urllib.parse.urlencode({"q": wort})))["props"]["pageProps"]
        for a in p.get("listItems") or []:
            gelesen += 1
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {gelesen} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(a):
    par = a.get("params") or {}
    ort = a.get("locationNames") or {}
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("listID"), titel=a.get("title") or "", link="https://www.custojusto.pt" + (a.get("url") or ""),
        land_code="PT", preis=a.get("price") or None, waehrung="EUR", km=zahl_aus_text(par.get("mileage") or par.get("km")),
        modelljahr=zahl_aus_text(par.get("regdate")), getriebe=par.get("gearbox") or "",
        ort=", ".join(x for x in (ort.get("county"), ort.get("district")) if x), beschreibung=f"{par.get('fuel') or ''} · {a.get('body') or ''}",
        fotos=[a["imageFullURL"]] if a.get("imageFullURL") else [], verkaeufer=a.get("name") or "", online_seit=a.get("listTime"))
