"""Seiten-Modul für ParuVendu.fr (Frankreich).

Suchseite /a/voiture-occasion/<marke>/<modell>/?p=N, 25 Anzeigen pro Seite als <article data-id=…>.
robots.txt sperrt nur /a/geo/*.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "ParuVendu.fr"
KUERZEL = "paruvendu"
FREITEXT = True
BASIS = "https://www.paruvendu.fr"


def _text(s):
    s = re.sub(r"<(svg|style|script)[^>]*>.*?</\1>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def suchen(melde=print):
    pfad = f"{BASIS}/a/voiture-occasion/{profile.F('marke')}/{profile.F('modell')}/"
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 40):
        h = abrufen(pfad + (f"?p={seite}" if seite > 1 else ""))
        if seite == 1:
            m = re.search(r"<h1[^>]*>\s*([\d\s]+)\s+annonce", h)
            gesamt = int(re.sub(r"\D", "", m.group(1))) if m else 0
        karten = re.findall(r'<article [^>]*data-id="(\d+)"[^>]*>(.*?)</article>', h, re.S)
        for kid, k in karten:
            fz = _umwandeln(kid, k)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(karten)
        if not karten or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(kid: str, k: str):
    link = re.search(r'href="(https://www\.paruvendu\.fr/a/voiture-occasion/[^"]+)"', k)
    if not link:
        return None
    titel_attr = html_lib.unescape((re.search(r'<a href="https://www\.paruvendu\.fr/a/voiture-occasion/[^"]+"\s+title="([^"]+)"', k) or [None, ""])[1])
    rest = re.sub(r"\bsouth_east\b|Garantie \d+ Mois", " ", _text(k))
    preis = re.search(r">\s*(\d[\d\s]*?)\s*&euro;", k)
    km = re.search(r"([\d\s]{1,9})\s*km\b", rest)
    jahr = re.search(r"Année\s+(\d{4})", rest)
    ort = re.search(r"([A-ZÀ-Ü][\w' \-À-ÿ]+)\s+\((\d{5})\)", rest)
    bild = re.search(r'<img src="([^"]+)"', k)
    # Titel: Zeile zwischen Preis und " - km"
    m = re.search(r"€\s+(.*?)\s+\d{4}\s+-\s+[\d\s]+km", rest)
    titel = m.group(1) if m else titel_attr
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=kid, titel=titel, link=link.group(1), land_code="FR",
        preis=int(re.sub(r"\D", "", preis.group(1))) if preis else None, waehrung="EUR",
        km=int(re.sub(r"\D", "", km.group(1))) if km else None, erstzulassung=jahr.group(1) if jahr else "",
        modell=titel_attr, beschreibung=rest[:700], fotos=[bild.group(1)] if bild else [],
        ort=f"{ort.group(2)} {ort.group(1)}" if ort else "", plz=ort.group(2) if ort else "",
        getriebe="Automatik" if "Boîte automatique" in rest else "Schaltgetriebe" if "Boîte manuelle" in rest else "",
    )
