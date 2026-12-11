"""Seiten-Modul für Marktplaats.nl (Niederlande). Technik: _marktplatz_technik.py"""
from . import _marktplatz_technik

NAME = "Marktplaats"
KUERZEL = "marktplaats"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _marktplatz_technik.suchen("https://www.marktplaats.nl", KUERZEL, "NL", melde)
