"""Seiten-Modul für OLX.ba (Bosnien und Herzegowina) – anderer Betreiber als die übrigen OLX-Seiten.

Freitextsuche /pretraga?q=…; jede Anzeige ist eine Karte mit Link /artikal/…, Titel, Kraftstoff,
km, Baujahr und Preis in Konvertibilna Marka (KM = BAM, fest 1,95583 je Euro). Blättern mit &page=2.
"""
import html as html_lib
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, zahl_aus_text

NAME = "OLX.ba (Bosnien)"
KUERZEL = "olxba"
FREITEXT = True


def suchen(melde=print):
    funde, gesehen = {}, set()
    for wort in [profile.F("modell")]:   # Suchwörter (BMW: 535i …) setzt main.py nacheinander
        q = wort if profile.FAMILIE == "bmw5" else f"{profile.F('marke')} {wort}"
        for seite in range(1, 11):
            try:
                h = abrufen("https://olx.ba/pretraga?" + urllib.parse.urlencode({"q": q, **({"page": seite} if seite > 1 else {})}))
            except SeitenFehler:
                if seite == 1:
                    raise
                break
            karten = _karten(h)
            neu = [k for k in karten if k[0] not in gesehen]
            if not neu:
                break
            for link, text, bild in neu:
                gesehen.add(link)
                fz = _umwandeln(link, text, bild)
                if fz:
                    funde[fz.schluessel] = fz
    melde(f"  {len(gesehen)} Anzeigen gelesen")
    return list(funde.values())


def _karten(h: str) -> list:
    ergebnis = []
    for teil in re.split(r'(?=<a href="/artikal/[^"]+" class="listing-media__link")', h)[1:]:
        link = re.match(r'<a href="(/artikal/[^"]+)"', teil).group(1)
        teil = teil[:6000]
        bild = re.search(r'<img src="([^"]+)"', teil)
        text = [x.strip() for x in html_lib.unescape(re.sub(r"<[^>]+>", "|", re.sub(r"<svg.*?</svg>", "", teil, flags=re.S))).split("|")]
        ergebnis.append((link, [x for x in text if x], bild.group(1) if bild else ""))
    return ergebnis


def _umwandeln(link, text, bild):
    text = [t for t in text if not t.startswith("Fotografija")]
    if not text:
        return None
    titel = text[0]
    km = next((zahl_aus_text(t) for t in text if re.fullmatch(r"[\d.]+\s*km", t)), None)
    jahr = next((int(t) for t in text if re.fullmatch(r"(?:19|20)\d\d", t)), None)
    preis = next((zahl_aus_text(t) for t in text if re.fullmatch(r"[\d.,]+\s*KM", t)), None)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=link.rsplit("-", 1)[-1], titel=titel, link="https://olx.ba" + link, land_code="BA",
        preis=preis, waehrung="BAM", km=km, modelljahr=jahr, beschreibung=" · ".join(text[1:8]),
        fotos=[bild] if bild else [])
