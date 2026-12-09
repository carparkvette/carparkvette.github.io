"""Seiten-Modul für Marktplaats.nl (Niederlande). Technik: _marktplatz_technik.py"""
from . import _marktplatz_technik

NAME = "Marktplaats"
KUERZEL = "marktplaats"


def suchen(melde=print):
    return _marktplatz_technik.suchen("https://www.marktplaats.nl", KUERZEL, "NL", melde)
