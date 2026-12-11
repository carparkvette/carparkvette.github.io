"""Seiten-Modul für markt.de (Deutschland – Kleinanzeigen, oft Privatverkäufer).

/fahrzeuge/autos/?keywords=<Suchwort>&page=N liefert fertige HTML-Karten (clsy-c-result-list-item).
"""
import html as htmlmod
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, abrufen

NAME = "markt.de (Deutschland)"
KUERZEL = "marktde"
BASIS = "https://www.markt.de"
MAX_SEITEN = 10


def _text(x: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def suchen(melde=print):
    woerter = ["BMW 535i", "BMW 540i"] if profile.FAMILIE == "bmw5" else [
        profile.F("Modell") if profile.FAMILIE in ("corvette", "mustang") else f"{profile.F('Marke')} {profile.F('Modell')}"]
    funde, gelesen, unvollstaendig = {}, 0, False
    for n, wort in enumerate(woerter):
        for seite in range(1, MAX_SEITEN + 1):
            url = f"{BASIS}/fahrzeuge/autos/?keywords={urllib.parse.quote(wort)}" + (f"&page={seite}" if seite > 1 else "")
            h = abrufen(url, pause=2.0 if (n or seite > 1) else 0)
            karten = re.split(r'<li class="clsy-c-result-list-item"', h.split("clsy-more-results")[0])[1:]
            gelesen += len(karten)
            for k in karten:
                fz = _umwandeln(k)
                if fz:
                    funde[fz.schluessel] = fz
            if f"page={seite + 1}" not in h or not karten:
                break
        else:
            unvollstaendig = True
    melde(f"  {gelesen} Anzeigen gelesen")
    if unvollstaendig:
        raise Teilergebnis(f"mehr als {MAX_SEITEN} Seiten", list(funde.values()))
    return list(funde.values())


def _umwandeln(k: str):
    link = re.search(r'<a href="(https://www\.markt\.de/[^"]+/a/([0-9a-f]+)/)[^"]*"', k)
    titel = re.search(r'class="clsy-c-result-list-item__title">(.*?)</h2>', k, re.S)
    if not link or not titel:
        return None
    feld = lambda n: (_text(m.group(1)) if (m := re.search(rf'class="clsy-c-result-list-item__{n}[^"]*">(.*?)</div>', k, re.S)) else "")
    preis = re.sub(r"[^\d]", "", feld("price-amount")) or None
    bild = re.search(r'<img src="(https://imagecache\.markt\.de/[^"]+)"', k)
    besch = feld("description")
    km = re.search(r"(\d{1,3}(?:[.\s]?\d{3})+|\d+)\s?(?:tkm|tsd\.?\s?km|km)\b", besch, re.I)
    ez = re.search(r"Erstzulassung:\s*((?:19|20)\d\d-\d\d)", besch)
    ks = re.search(r"Kilometerstand:\s*(\d+)", besch)
    ps = re.search(r"Leistung:\s*(\d+)\s*PS", besch)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=link.group(2), titel=_text(titel.group(1)), link=link.group(1), land_code="DE",
        preis=preis, waehrung="EUR", modell=_text(titel.group(1)), fotos=[bild.group(1)] if bild else [],
        ort=feld("location"), online_seit=feld("date"), beschreibung=besch,
        km=int(ks.group(1)) if ks else (int(re.sub(r"\D", "", km.group(1))) * (1000 if re.search(r"tkm|tsd", km.group(0), re.I) else 1) if km else None),
        erstzulassung=ez.group(1) if ez else "", ps=int(ps.group(1)) if ps else None,
        verkaeufer="Händler" if "gewerblich" in k.lower() else "Privat",
    )
