"""Seiten-Modul für Gumtree (Großbritannien, Kleinanzeigen von Privat und Händlern).

robots.txt erlaubt die Suchseiten, aber nach ein paar schnellen Abrufen kommt eine Bot-Prüfung.
Darum: nur EINMAL AM TAG (siehe main.py), je Modell nur die erste Trefferseite, 60 s Pause.
Kommt eine Bot-Prüfung, hört das Modul für heute auf – es wird nichts umgangen.
Die Liste endet bei "Results from outside your search" (Vorschläge anderer Autos) – danach wird nichts gelesen.
"""
import html as H
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Uebersprungen, abrufen, bot_pruefung

NAME = "Gumtree (UK, 1× täglich)"
KUERZEL = "gumtree"
EINMAL_AM_TAG = True
BASIS = "https://www.gumtree.com"
PAUSE = 60.0
# Pfad je Fahrzeugfamilie (Marke/Modell wie in den Gumtree-Adressen)
PFADE = {"corvette": "chevrolet/corvette", "mustang": "ford/mustang", "bmw5": "bmw/5-series",
         "audis4": "audi/s4", "audis5": "audi/s5", "audis6": "audi/s6", "audis7": "audi/s7"}


def _pfad():
    for schluessel, pfad in PFADE.items():
        if (profile.FAMILIE or "corvette").startswith(schluessel):
            return pfad
    raise Uebersprungen("Modell bei Gumtree nicht vorhanden")


def _teile(t: str) -> list[str]:
    t = re.sub(r"<style[^>]*>.*?</style>|<script[^>]*>.*?</script>", "", t, flags=re.S)
    return [H.unescape(x).strip() for x in re.split(r"<[^>]+>", t) if x.strip()]


def suchen(melde=print):
    pfad = _pfad()
    try:
        h = abrufen(f"{BASIS}/cars/uk/{pfad}", pause=PAUSE, versuche=1)
    except SeitenFehler as f:
        raise Uebersprungen(f"heute gesperrt ({f}) – morgen wieder") from f
    if bot_pruefung(h):
        raise Uebersprungen("Bot-Prüfung – heute nicht weiter")
    h = h.split("nearby-recommendations")[0].split("Results from outside your search")[0]
    funde = {}
    for block in h.split('data-q="search-result"')[1:]:
        link = re.search(r'href="(/p/[^"]+/(\d+))"', block)
        if not link:
            continue
        t = _teile(block[:8000])
        # Reihenfolge: [Foto-Zähler …] Titel | Baujahr | 33,000 miles | Trade/Private | Kraftstoff | cc | Ort | £ | Preis
        try:
            i_mi = next(i for i, x in enumerate(t) if re.fullmatch(r"[\d,]+ miles", x))
        except StopIteration:
            continue
        jahr = int(t[i_mi - 1]) if re.fullmatch(r"(19|20)\d\d", t[i_mi - 1]) else None
        titel = t[i_mi - 2] if jahr else t[i_mi - 1]
        # Gumtree nennt das Jahr der UK-Zulassung; bei Importen (z. B. "1967 … C2", zugelassen 1998) gilt das Jahr im Titel
        im_titel = re.search(r"\b(19[5-9]\d|20[0-3]\d)\b", titel)
        if im_titel:
            jahr = int(im_titel.group(1))
        preis = None
        if "£" in t:
            p = t.index("£")
            if p + 1 < len(t) and re.fullmatch(r"[\d,]+", t[p + 1]):
                preis = int(t[p + 1].replace(",", ""))
        art = t[i_mi + 1] if i_mi + 1 < len(t) else ""
        ort = next((x for x in t[i_mi + 2:i_mi + 7] if "," in x and not x.endswith("cc")), "")
        bild = re.search(r'<img[^>]+src="(https://img\.gumtree\.com/[^"]+)"', block)
        fz = fahrzeug_bauen(
            quelle=KUERZEL, quell_id=link.group(2), titel=titel, link=BASIS + link.group(1), land_code="GB",
            preis=preis, waehrung="GBP", meilen=int(t[i_mi].split()[0].replace(",", "")), modelljahr=jahr,
            ort=ort, fotos=[bild.group(1)] if bild else [],
            verkaeufer="Händler" if art == "Trade" else "Privat" if art == "Private" else "")
        if fz:
            funde[fz.schluessel] = fz
    melde(f"  {len(funde)} passende Autos (nur erste Trefferseite)")
    return list(funde.values())
