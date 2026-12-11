"""Seiten-Modul für PicknBuy24 (Japan-Export, viele Händler-Autos).

/usedcar/?maker=<marke>&model=<modell>&limit=100&page=N – jede Karte beginnt mit "Ref No.<nr>"
und nennt Baujahr, Preis (US$), km, Hubraum, Getriebe. robots.txt erlaubt die Liste.
"""
import html as html_lib
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "PicknBuy24 (Japan)"
KUERZEL = "picknbuy24"
BASIS = "https://www.picknbuy24.com"


def _text(h: str) -> str:
    h = re.sub(r"<(svg|style|script)[^>]*>.*?</\1>", "", h, flags=re.S)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " | ", h)))


def suchen(melde=print):
    q = urllib.parse.urlencode({"maker": profile.F("marke"), "model": profile.F("modell")})
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 20):
        h = abrufen(f"{BASIS}/usedcar/?{q}&limit=100" + (f"&page={seite}" if seite > 1 else ""))
        g = re.search(r"Result:\s*(?:<[^>]+>\s*)*([\d,]+)", h)
        gesamt = int(g.group(1).replace(",", "")) if g else 0
        teile = re.split(r"Ref No\.(\d{8,})", _text(h))
        karten = list(zip(teile[1::2], teile[2::2]))
        for nr, k in karten:
            fz = _umwandeln(nr, k[:900], h)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(karten)
        if len(karten) < 100 or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Autos gelesen")
    return list(funde.values())


def _umwandeln(nr: str, k: str, h: str):
    titel = re.match(r"[\s|]*((?:19|20)\d\d\s+[^|]+)", k)
    if not titel:
        return None
    titel = titel.group(1).strip()
    preis = re.search(r"US\$\s?([\d,]+)", k)
    km = re.search(r"([\d,]+)\s*km\b", k)
    ccm = re.search(r"([\d,]+)\s*cc\b", k)
    link = re.search(rf'href="(/detail/[^"]*/{nr}\.html)"', h)
    getriebe = re.search(r"\|\s*(AT|MT)\s*\|", k)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr, titel=titel, link=BASIS + (link.group(1) if link else f"/detail/?refno={nr}"),
        land_code="JP", preis=int(preis.group(1).replace(",", "")) if preis else None, waehrung="USD",
        km=int(km.group(1).replace(",", "")) if km else None, erstzulassung=titel[:4], modell=titel,
        hubraum=round(int(ccm.group(1).replace(",", "")) / 1000, 1) if ccm else None,
        getriebe={"AT": "Automatik", "MT": "Schaltgetriebe"}.get(getriebe.group(1) if getriebe else "", ""),
        fotos=[f"{BASIS}/photo/{nr}/01.jpg/resize/640x480"], verkaeufer="Händler (Export Japan)",
        beschreibung="Preis FOB Japan (zzgl. Verschiffung) · " + k[:300],
    )
