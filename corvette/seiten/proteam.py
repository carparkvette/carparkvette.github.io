"""Seiten-Modul für ProTeam Corvette (USA, Händler in Ohio – vor allem Klassiker).

Die modernen Corvettes (1997–2017) stehen auf /2004.html, jedes Auto hat eine Seite /cars/<nr>.htm
mit einem Absatz Text ("1999 Corvette Coupe, … 23,456 actual miles … $34,995") und Fotos.
Oft ist die Liste leer – dann einfach 0 Treffer. Keine robots.txt (404) – alles erlaubt.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, Uebersprungen

NAME = "ProTeam Corvette (USA)"
KUERZEL = "proteam"
BASIS = "https://www.proteamcorvette.com/"


def suchen(melde=print):
    if profile.FAMILIE != "corvette":
        raise Uebersprungen("ProTeam: nur Corvettes")
    h = abrufen(BASIS + "2004.html")
    autos = [x for x in dict.fromkeys(re.findall(r'href="(?:https?://(?:www\.)?proteamcorvette\.com/|/)?(cars/[^"#?]+\.html?)"', h))]
    funde = []
    for a in autos:
        try:
            fz = _umwandeln(a, abrufen(BASIS + a))
        except Exception as e:  # noqa: BLE001
            melde(f"  {a}: {e}")
            continue
        if fz:
            funde.append(fz)
    melde(f"  {len(autos)} Autos 1997–2017 im Bestand")
    return funde


def _umwandeln(a: str, h: str):
    t = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", h.replace("&nbsp;", " "))))
    kopf = re.search(r"\b((?:19|20)\d\d)\s+Corvette\b([^,.]{0,40})", t)
    if not kopf or int(kopf.group(1)) < 1997:
        return None
    preis = re.search(r"\$\s?([\d,]{4,})", t)
    meilen = re.search(r"([\d,]{3,})\s+(?:actual\s+|original\s+|documented\s+)?miles", t, re.I)
    start = t.find(kopf.group(0))
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.split("/")[-1].split(".")[0], titel=f"{kopf.group(1)} Chevrolet Corvette{kopf.group(2)}".strip(),
        link=BASIS + a, land_code="US", preis=int(preis.group(1).replace(",", "")) if preis else None, waehrung="USD",
        meilen=int(meilen.group(1).replace(",", "")) if meilen else None, modelljahr=int(kopf.group(1)),
        modell="Chevrolet Corvette", beschreibung=t[start:start + 3000], ort="Napoleon, Ohio", verkaeufer="ProTeam Corvette",
        fotos=[BASIS + "cars/" + x for x in re.findall(r'<img[^>]+src="(photos/[^"]+)"', h)][:30],
    )
