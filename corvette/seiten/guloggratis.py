"""Seiten-Modul für GulogGratis.dk (Dänemark, Kleinanzeigen) – Freitextsuche, Blättern mit ?page=2.
Technik: _jsonld_technik.py"""
from .. import profile
from . import _jsonld_technik

NAME = "GulogGratis (Dänemark)"
KUERZEL = "guloggratis"
FREITEXT = True


def suchen(melde=print):
    alle = []
    for wort in [profile.F("modell")]:   # Suchwörter (BMW: 535i …) setzt main.py nacheinander
        q = wort.replace(" ", "-").lower()
        alle += _jsonld_technik.suchen(lambda n: f"https://www.guloggratis.dk/s/q-{q}/" + (f"?page={n}" if n > 1 else ""),
                                       KUERZEL, "DK", "DKK", melde, max_seiten=10)
    return list({f.schluessel: f for f in alle}.values())
