"""Gemeinsame Technik von Bazos.cz und Bazos.sk (einfache HTML-Seiten).

Suche: ?hledat=corvette&rubriky=auto, 40 Anzeigen pro Seite,
weitere Seiten über den Parameter crp=40, 80, ... (Startposition)
Baujahr und Kilometer stehen nur im Text; die C5-Prüfung liest sie dort heraus.
"""
import html as html_lib
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, zahl_aus_text


def suchen(basis: str, kuerzel: str, land: str, waehrung: str, melde=print):
    funde, gelesen, gesamt = {}, 0, None
    offset = 0
    while offset < 2000:
        p = {"hledat": profile.F("modell"), "rubriky": "auto", "hlokalita": "", "humkreis": "25",
             "cenaod": "", "cenado": "", "Submit": "Hledat", "order": "", "crp": offset or "", "kitx": "ne"}
        html = abrufen(f"{basis}/?" + urllib.parse.urlencode(p))
        if gesamt is None:
            m = re.search(r"Zobraz\w*\s+\d+-\d+\s+\w+\s+z\s+([\d\s]+)", html)
            gesamt = int(re.sub(r"\D", "", m.group(1))) if m else 0
        anzeigen = _lesen(html, basis)
        if not anzeigen:
            break
        gelesen += len(anzeigen)
        for a in anzeigen:
            fz = fahrzeug_bauen(quelle=kuerzel, land_code=land, waehrung=waehrung, **a)
            if fz:
                funde[fz.schluessel] = fz
        offset += len(anzeigen)
        if gesamt and gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen mit 'corvette' gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"{basis}: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _text(s: str) -> str:
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def _lesen(html: str, basis: str) -> list[dict]:
    ergebnis = []
    for block in re.split(r'<div class="inzeraty inzeratyflex">', html)[1:]:
        link = re.search(r'<h2 class=nadpis><a href="(/inzerat/(\d+)/[^"]+)">(.*?)</a>', block, re.S)
        if not link:
            continue
        pfad, adid, titel = link.group(1), link.group(2), _text(link.group(3))
        beschreibung = _text((re.search(r"<div class=popis>(.*?)</div>", block, re.S) or [None, ""])[1])
        preis_text = _text((re.search(r'<div class="inzeratycena">(.*?)</div>', block, re.S) or [None, ""])[1])
        lok = (re.search(r'<div class="inzeratylok">(.*?)</div>', block, re.S) or [None, ""])[1]
        ort, _, plz = lok.partition("<br>")
        bild = re.search(r'<img src="([^"]+/img/)1t(/[^"?]+)', block)
        km = re.search(r"(\d[\d\s.]{2,8})\s*km\b", beschreibung, re.I)
        ergebnis.append(dict(
            quell_id=adid, titel=titel, link=basis + pfad, beschreibung=beschreibung,
            preis=zahl_aus_text(preis_text.replace(" ", "")) if re.search(r"\d", preis_text) else None,
            ort=_text(ort), plz=_text(plz), km=zahl_aus_text(km.group(1).replace(" ", "")) if km else None,
            fotos=[bild.group(1) + "1" + bild.group(2)] if bild else [],
        ))
    return ergebnis
