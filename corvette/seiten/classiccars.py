"""Seiten-Modul für ClassicCars.com (USA, Börse für Liebhaberfahrzeuge).

Suche: /listings/find/1997-2004/chevrolet/corvette  (15 pro Seite, weitere mit ?p=2 ...)
Jedes Inserat hat einen Datenblock (ld+json) mit Jahr, Preis, Foto und Link.
Der Ort steht im Bild-Text ("for sale in Mankato, Minnesota"), die PLZ am Ende des Links.
Preis 0 = "Preis auf Anfrage".
"""
import html as html_lib
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "ClassicCars.com"
KUERZEL = "classiccars"
BASIS = "https://classiccars.com"


def suchen(melde=print):
    funde = {}
    for p in profile.aktive():
        von, bis = p.such_jahre
        funde.update(_suchen(von, bis, melde))
    return list(funde.values())


def _suchen(von, bis, melde):
    funde, gelesen, gesamt = {}, 0, None
    for seite in range(1, 60):
        html = abrufen(f"{BASIS}/listings/find/{von}-{bis}/{profile.F('marke')}/{profile.F('modell')}" + (f"?p={seite}" if seite > 1 else ""))
        if gesamt is None:
            m = re.search(r"([\d,]+)\s+vehicles matched", html)
            gesamt = int(m.group(1).replace(",", "")) if m else 0
        bloecke = html.split('class="search-result-item')[1:]
        if not bloecke:
            break
        gelesen += len(bloecke)
        for b in bloecke:
            fz = _umwandeln(b)
            if fz:
                funde[fz.schluessel] = fz
        if gesamt and gelesen >= gesamt:
            break
    melde(f"  {von}–{bis}: {gelesen} von {gesamt} Inseraten gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"ClassicCars: nur {gelesen} von {gesamt} gelesen")
    return funde


def _umwandeln(b: str):
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', b, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(1), strict=False)
    except ValueError:
        return None
    angebot = d.get("offers") or {}
    pfad = angebot.get("url") or ""
    nummer = re.search(r"/listings/view/(\d+)/", pfad)
    if not nummer:
        return None
    ort = re.search(r'for sale in ([^"]+)"', b)
    plz = re.search(r"-(\d{5})$", pfad)
    bild = ((d.get("image") or {}).get("url") or "").replace("-thumb.jpg", "-std.jpg")
    preis = float(angebot.get("price") or 0) or None
    titel = html_lib.unescape(d.get("name") or "")
    beschreibung = html_lib.unescape(d.get("description") or "")
    meilen = re.search(r"([\d,]{2,7})\s*(?:actual\s+|original\s+)?miles", beschreibung, re.I)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nummer.group(1), titel=titel, link=BASIS + pfad, land_code="US",
        preis=preis, waehrung=angebot.get("priceCurrency") or "USD",
        meilen=int(meilen.group(1).replace(",", "")) if meilen else None,
        ort=html_lib.unescape(ort.group(1)) if ort else "", plz=plz.group(1) if plz else "",
        modelljahr=int(d["modelDate"]) if str(d.get("modelDate") or "").isdigit() else None,
        modell=f"{profile.F('Marke')} {d.get('model') or ''}", beschreibung=beschreibung,
        fotos=[bild] if bild else [], verkaeufer="Händler/Privat (ClassicCars.com)",
    )
