"""Seiten-Modul für VetteFinders.com (USA – Kleinanzeigen nur für Corvettes, viele Privatverkäufer).

Je Generation eine Liste /index.cfm/fuseaction/corvette.CarAds/gen/<5|6|7>/… mit Preis, Jahr,
Karosserie, Farbe, Meilen. robots.txt sperrt nur die Register-Seiten und /admin/.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "VetteFinders (USA)"
KUERZEL = "vettefinders"
BASIS = "https://www.vettefinders.com/index.cfm/fuseaction/corvette"
GEN = {"c5": 5, "c6": 6, "c7z06": 7}


def suchen(melde=print):
    funde, gelesen = {}, 0
    for p in profile.aktive():
        g = GEN.get(p.id)
        if not g:
            continue
        h = abrufen(f"{BASIS}.CarAds/gen/{g}/c{g}-corvettes-for-sale.htm")
        ids = list(dict.fromkeys(re.findall(rf"corvette\.cardetail/g/{g}/id/(\d+)/", h)))
        pos = [h.find(f"/id/{i}/") for i in ids]
        for n, (aid, start) in enumerate(zip(ids, pos)):
            ende = pos[n + 1] if n + 1 < len(pos) else start + 3000
            fz = _umwandeln(g, aid, h[start:ende], h)
            gelesen += 1
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {gelesen} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(g: int, aid: str, k: str, h: str):
    t = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", k)))
    preis = re.search(r"\$\s?([\d,]+)(?:\.\d\d)?", t)
    jahr = re.search(r"\b(19[5-9]\d|20[0-3]\d)\s+Corvette", t)
    meilen = re.search(r"([\d,]+)\s*mi\b", t)
    slug = re.search(rf'href="(/index\.cfm/fuseaction/corvette\.cardetail/g/{g}/id/{aid}/[^"]+)"', h)
    bild = re.search(r'<img[^>]+src="([^"]+)"', k)
    titel = re.search(r"(\d{4}\s+Corvette(?:\s+[A-Z][\w\- ]{0,30})?)", t)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=aid, titel=f"Chevrolet {titel.group(1).strip() if titel else 'Corvette'} C{g}",
        link="https://www.vettefinders.com" + (slug.group(1) if slug else f"/index.cfm/fuseaction/corvette.cardetail/g/{g}/id/{aid}/"),
        land_code="US", preis=int(preis.group(1).replace(",", "")) if preis else None, waehrung="USD",
        meilen=int(meilen.group(1).replace(",", "")) if meilen else None,
        modelljahr=int(jahr.group(1)) if jahr else None, modell=f"Corvette C{g}", beschreibung=t[:500],
        fotos=["https://www.vettefinders.com" + bild.group(1) if bild.group(1).startswith("/") else bild.group(1)] if bild else [],
    )
