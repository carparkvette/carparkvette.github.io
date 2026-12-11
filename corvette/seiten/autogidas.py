"""Seiten-Modul für Autogidas.lt (Litauen, zweite große Börse neben Autoplius).

Suchseite /skelbimai/automobiliai/?f_1[0]=<Marke>&f_model_14[0]=<Modell>&page=N (20 pro Seite).
robots.txt sperrt /paieska*, /ajax*, /v2/api/ – die /skelbimai/-Suche ist erlaubt.
"""
import html as html_lib
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "Autogidas.lt"
KUERZEL = "autogidas"
FREITEXT = True
BASIS = "https://autogidas.lt"


def _text(s):
    s = re.sub(r"<(svg|style|script)[^>]*>.*?</\1>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def suchen(melde=print):
    q = urllib.parse.urlencode({"f_1[0]": profile.F("Marke"), "f_model_14[0]": profile.F("Modell")})
    funde, gelesen = {}, 0
    for seite in range(1, 40):
        h = abrufen(f"{BASIS}/skelbimai/automobiliai/?{q}" + (f"&page={seite}" if seite > 1 else ""))
        karten = re.findall(r'<article [^>]*data-price="([\d.]*)"[^>]*>(.*?)</article>', h, re.S)
        for preis, k in karten:
            fz = _umwandeln(preis, k)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(karten)
        if not karten or f"page={seite + 1}" not in h:
            break
    melde(f"  {gelesen} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(preis: str, k: str):
    link = re.search(r'href="(/skelbimas/[^"]+?-(\d{6,})\.html)"', k)
    if not link:
        return None
    titel = html_lib.unescape((re.search(r'class="item-link[^"]*"[^>]*title="([^"]+)"', k) or [None, ""])[1])
    rest = _text(k)
    km = re.search(r"([\d\s]{1,9})\s*km\b", rest)
    kw = re.search(r"/\s*(\d{2,3})\s*kW", rest)
    ccm = re.search(r"(\d\.\d)\s*L\b", rest)
    jahr = re.search(r"\b(19[5-9]\d|20[0-3]\d)\s*m\.", rest)
    ort = re.search(r"([A-ZĄČĘĖĮŠŲŪŽ][\wąčęėįšųūž\- ]+),\s*Lietuva", rest)
    bild = re.search(r'src="(https://img\.autogidas\.lt/[^"]+)"', k)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=link.group(2), titel=titel, link=BASIS + link.group(1), land_code="LT",
        preis=float(preis) if preis else None, waehrung="EUR",
        km=int(re.sub(r"\D", "", km.group(1))) if km else None, erstzulassung=jahr.group(1) if jahr else "",
        modell=titel, beschreibung=rest[:600], fotos=[bild.group(1)] if bild else [],
        ps=round(int(kw.group(1)) * 1.36) if kw else None, hubraum=float(ccm.group(1)) if ccm else None,
        ort=ort.group(1).strip() if ort else "",
        getriebe="Automatik" if "Automatinė" in rest else "Schaltgetriebe" if "Mechaninė" in rest else "",
    )
