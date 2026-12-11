"""Seiten-Modul für Autoplius.lt (Litauen, größte Autobörse im Baltikum – viele Importe aus DE/USA).

Die Suchseite /skelbimai/naudoti-automobiliai/<marke>/<modell>?page_nr=N liefert HTML-Karten
(class="announcement-item"), 20 pro Seite.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "Autoplius.lt"
KUERZEL = "autoplius"
FREITEXT = True   # bei BMW: je eine Suche für 535 und 540
BASIS = "https://autoplius.lt"


def _text(s):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def suchen(melde=print):
    pfad = f"{BASIS}/skelbimai/naudoti-automobiliai/{profile.F('marke')}/{profile.F('modell')}"
    funde, gelesen, gesamt = {}, 0, None
    for seite in range(1, 40):
        h = abrufen(f"{pfad}?page_nr={seite}" if seite > 1 else pfad)
        if gesamt is None:
            m = re.search(r'class="result-count">\s*\((\d+)\)', h)
            gesamt = int(m.group(1)) if m else 0
        starts = [m.start() for m in re.finditer(r'<a\s[^>]*class="announcement-item[^"]*"[^>]*>', h)]
        karten = [h[s:e] for s, e in zip(starts, starts[1:] + [len(h)])]
        neu = 0
        for k in karten:
            fz = _umwandeln(k)
            if fz and fz.schluessel not in funde:
                funde[fz.schluessel] = fz
            neu += 1
        gelesen += neu
        if not neu or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(k: str):
    for marke in ('Visi skelbimai', 'class="pagination', 'class="search-list-footer', '<footer'):
        if marke in k:
            k = k[:k.find(marke)]
    k = k[:7000]
    link = re.search(r'href="(https://autoplius\.lt/skelbimai/[^"]+?-(\d{6,})\.html)"', k) or \
        re.search(r'href="(/skelbimai/[^"]+?-(\d{6,})\.html)"', k)
    if not link:
        return None
    url = link.group(1) if link.group(1).startswith("http") else BASIS + link.group(1)
    titel = _text((re.search(r'class="announcement-title">(.*?)</div>', k, re.S) or [None, ""])[1])
    param = _text((re.search(r'class="announcement-title-parameters">(.*?)</div>\s*</div>', k, re.S) or [None, ""])[1])
    preis = re.search(r"([\d\s]{3,})\s*(?:&euro;|€)", k)
    rest = _text(k)
    km = re.search(r"([\d\s]{1,9})\s*km\b", rest)
    kw = re.search(r"(\d{2,3})\s*kW", rest)
    jahr = re.search(r"\b(19[5-9]\d|20[0-3]\d)\b", param) or re.search(r"\b(19[5-9]\d|20[0-3]\d)(?:-\d{2})?\b", rest)
    bild = re.search(r'src="(https://autoplius-img[^"]+)"', k)
    ort = re.search(r'class="bottom-aligner"[^>]*>\s*([^<]{2,40})<', k)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=link.group(2), titel=f"{titel} {param}".strip(), link=url, land_code="LT",
        preis=int(re.sub(r"\D", "", preis.group(1))) if preis else None, waehrung="EUR",
        km=int(re.sub(r"\D", "", km.group(1))) if km else None, erstzulassung=jahr.group(1) if jahr else "",
        modell=titel, beschreibung=rest[:600], fotos=[bild.group(1)] if bild else [],
        ps=round(int(kw.group(1)) * 1.36) if kw else None, ort=ort.group(1).strip() if ort else "",
        getriebe="Automatik" if re.search(r"Automatinė", rest) else "Schaltgetriebe" if re.search(r"Mechaninė", rest) else "",
    )
