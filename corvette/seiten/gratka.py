"""Seiten-Modul für Gratka / motogratka.pl (Polen, Kleinanzeigen und Händler).

Trefferseite /motoryzacja/osobowe/<marke>/<modell>; jede Anzeige ist ein <article class="teaserUnified">
mit Titel, Ort, Eckdaten (Przebieg = km, Rok produkcji = Baujahr) und Preis. Blättern mit ?page=2.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, zahl_aus_text

NAME = "Gratka (Polen)"
KUERZEL = "gratka"


def _txt(s):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def suchen(melde=print):
    basis = f"https://motogratka.pl/motoryzacja/osobowe/{profile.F('marke')}/{profile.F('modell')}"
    funde, gesehen = {}, set()
    for seite in range(1, 21):
        try:
            h = abrufen(basis + (f"?page={seite}" if seite > 1 else ""))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        karten = re.findall(r'<article class="teaserUnified[^"]*"[^>]*id="item-(\d+)"[^>]*data-href="([^"]+)"(.*?)</article>', h, re.S)
        neu = [k for k in karten if k[0] not in gesehen]
        if not neu:
            break
        for nr, link, k in neu:
            gesehen.add(nr)
            fz = _umwandeln(nr, link, k)
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {len(gesehen)} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(nr, link, k):
    titel = _txt((re.search(r'teaserUnified__title[^>]*>(.*?)</h2>', k, re.S) or [None, ""])[1])
    werte = {}
    for li in re.findall(r'teaserUnified__listItem[^>]*>(.*?)</li>', k, re.S):
        if ":" in _txt(li):
            a, b = _txt(li).split(":", 1)
            werte[a.strip().lower()] = b.strip()
    bild = re.search(r'<img[^>]*src="([^"]+)"', k)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr, titel=titel, link=link, land_code="PL",
        preis=zahl_aus_text(_txt((re.search(r'teaserUnified__price[^>]*>(.*?)</p>', k, re.S) or [None, ""])[1])), waehrung="PLN",
        km=zahl_aus_text(werte.get("przebieg")), modelljahr=zahl_aus_text(werte.get("rok produkcji")),
        ort=_txt((re.search(r'teaserUnified__location[^>]*>(.*?)</span>', k, re.S) or [None, ""])[1]),
        beschreibung=" · ".join(f"{a}: {b}" for a, b in werte.items()) + " · " + _txt((re.search(r'teaserUnified__description[^>]*>(.*?)</p>', k, re.S) or [None, ""])[1]),
        fotos=[bild.group(1).replace("_small_256x175", "_large_374x255")] if bild else [])
