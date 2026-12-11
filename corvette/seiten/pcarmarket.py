"""Seiten-Modul für PCARMARKET (USA – Online-Auktionen, vor allem Sportwagen).

/search?q=<Suchwort>&stage=live zeigt nur laufende Auktionen als fertiges HTML (Karten mit /auction/-Link).
Preis = aktuelles Gebot (fehlt, solange niemand geboten hat).
"""
import html as htmlmod
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "PCARMARKET (Auktionen USA)"
KUERZEL = "pcarmarket"
BASIS = "https://www.pcarmarket.com"


def suchen(melde=print):
    woerter = ["BMW 535i", "BMW 540i"] if profile.FAMILIE == "bmw5" else [f"{profile.F('Marke')} {profile.F('Modell')}"]
    funde, gelesen = {}, 0
    for n, wort in enumerate(woerter):
        h = abrufen(f"{BASIS}/search?q={urllib.parse.quote(wort)}&stage=live", pause=2.0 if n else 0)
        teile = re.split(r'(?=<a href="/auction/)', h)[1:]
        gelesen += len(teile)
        for k in teile:
            fz = _umwandeln(k[:8000])
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {gelesen} laufende Auktionen gelesen")
    return list(funde.values())


def _umwandeln(k: str):
    link = re.match(r'<a href="(/auction/[^"]+)"', k).group(1)
    titel = re.search(r"<h2[^>]*>(.*?)</h2>", k, re.S)
    if not titel:
        return None
    titel = htmlmod.unescape(re.sub(r"<[^>]+>", "", titel.group(1))).strip()
    spans = [htmlmod.unescape(s).strip() for s in re.findall(r'<span class="truncate[^"]*">([^<]*)</span>', k)]
    bild = re.search(r'<img src="([^"]+)"', k)
    gebot = re.search(r"Current bid.*?\$\s?([\d,]+)", k, re.S)
    meilen = re.match(r"([\d,]+)-Mile", titel)
    jahr = re.search(r"\b(19|20)\d\d\b", titel)
    land = {"United States": "US", "Canada": "CA"}.get(spans[1] if len(spans) > 1 else "", "US")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=link.rsplit("-", 1)[-1], titel=titel, link=BASIS + link, land_code=land,
        preis=float(gebot.group(1).replace(",", "")) if gebot else None, waehrung="CAD" if land == "CA" else "USD",
        meilen=int(meilen.group(1).replace(",", "")) if meilen else None,
        modelljahr=int(jahr.group(0)) if jahr else None, modell=titel, art="Auktion",
        fotos=[htmlmod.unescape(bild.group(1))] if bild else [], ort=spans[0] if spans else "",
        verkaeufer="PCARMARKET (Auktion)", beschreibung="Laufende Online-Auktion – Preis = aktuelles Gebot",
    )
