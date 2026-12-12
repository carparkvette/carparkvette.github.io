"""Seiten-Modul für Car & Classic (Großbritannien + Europa, Liebhaber- und Sportwagen).

Die Seite erlaubt Suchen (robots.txt), sperrt aber nach einigen schnellen Abrufen für ein paar Minuten.
Darum: nur EINMAL AM TAG (siehe main.py), lange Pausen, nur die erste Trefferseite je Suchwort (sperrt schon nach 2 Abrufen kurz hintereinander).
Kommt eine Sperre, hört das Modul für heute auf – es wird nichts umgangen.
Daten: JSON-LD (Titel, Preis in GBP/EUR, Baujahr, Meilen, Foto). Ein Land steht nicht in der Liste:
GBP = Großbritannien, sonst "Europa".
"""
import urllib.parse

from .. import profile
from . import _jsonld_technik
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen

NAME = "Car & Classic (UK/EU, 1× täglich)"
KUERZEL = "carandclassic"
EINMAL_AM_TAG = True
FREITEXT = True
PAUSE = 25.0


def suchen(melde=print):
    # Corvette/Mustang stehen dort oft ohne Marke im Titel ("2006 Corvette C6") -> nur Modell suchen
    wort = profile.F("modell") if profile.FAMILIE in ("corvette", "mustang") else f"{profile.F('marke')} {profile.F('modell')}"
    adresse = lambda n: "https://www.carandclassic.com/search?" + urllib.parse.urlencode({"q": wort, **({"page": n} if n > 1 else {})})
    funde = []
    # je Währung getrennt einordnen (GBP = UK); die Technik liest alles in einem Durchgang
    try:
        funde = _jsonld_technik.suchen(adresse, KUERZEL, "EU", "EUR", melde, max_seiten=1, pause=PAUSE)
    except Teilergebnis as t:
        funde = t.funde
        melde(f"  Sperre nach einigen Seiten – Rest morgen ({len(funde)} Autos)")
    except SeitenFehler as f:
        raise Uebersprungen(f"heute gesperrt ({f}) – morgen wieder") from f
    for fz in funde:
        if (fz.waehrung or "").upper() == "GBP":
            fz.land = "Großbritannien"
    return funde
