"""Seiten-Modul für Corvette Mike (USA, Kalifornien – Corvette-Spezialhändler seit 1983).

Der Bestand kommt über die offene WordPress-Schnittstelle /wp-json/wp/v2/inventory (robots.txt erlaubt).
Nur Corvettes der gesuchten Baujahre; Details (Meilen, VIN, Getriebe) von der Fahrzeugseite.
Preise nennt der Händler meist nur auf Anfrage. Nur für die Corvette-Familie.
"""
import html as htmlmod
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "Corvette Mike (USA)"
KUERZEL = "corvettemike"
BASIS = "https://corvettemike.com"


def suchen(melde=print):
    if profile.FAMILIE != "corvette":
        return []
    jahre = {j for p in profile.aktive() for j in p.modelljahre}
    liste = json.loads(abrufen(f"{BASIS}/wp-json/wp/v2/inventory?per_page=100&search=corvette"))
    funde = {}
    for x in liste:
        titel = htmlmod.unescape(x["title"]["rendered"])
        jahr = re.match(r"((?:19|20)\d\d)", titel)
        if "corvette" not in titel.lower() or not jahr or int(jahr.group(1)) not in jahre \
                or any("sold" in c for c in x.get("class_list") or []):
            continue
        fz = _umwandeln(x, titel, int(jahr.group(1)))
        if fz:
            funde[fz.schluessel] = fz
    melde(f"  {len(liste)} Fahrzeuge gelesen, {len(funde)} aus den gesuchten Baujahren")
    return list(funde.values())


def _umwandeln(x: dict, titel: str, jahr: int):
    h = abrufen(x["link"], pause=2.0)
    t = re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " | ", h, flags=re.S)))
    feld = lambda n: (m.group(1).strip() if (m := re.search(rf"\| {n} [| ]+([^|]+?) \|", t)) else "")
    if "sold" in feld("Location").lower():
        return None
    meilen = re.sub(r"\D", "", feld("Mileage"))
    preis = re.search(r'vehicle-price[^>]*>\s*\$([\d,]+)', h)
    bild = re.search(r'og:image" content="([^"]+)', h)
    getriebe = feld("Transmission")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=x["id"], titel=titel, link=x["link"], land_code="US",
        preis=float(preis.group(1).replace(",", "")) if preis else None, waehrung="USD",
        meilen=int(meilen) if meilen else None, modelljahr=jahr, vin=feld("VIN Number"), modell=titel,
        farbe=feld("Exterior Color"), getriebe="Schaltgetriebe" if re.search(r"manual|speed (?:stick|man)", getriebe, re.I) else ("Automatik" if getriebe else ""),
        fotos=[bild.group(1)] if bild else [], verkaeufer="Corvette Mike (Händler)",
        beschreibung=f"{feld('Engine')} · {getriebe} · {feld('Body Style')} · Preis auf Anfrage",
    )
