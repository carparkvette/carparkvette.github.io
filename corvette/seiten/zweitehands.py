"""Seiten-Modul für 2dehands.be / 2ememain.be (Belgien). Technik: _marktplatz_technik.py"""
from . import _marktplatz_technik

NAME = "2dehands"
KUERZEL = "2dehands"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _marktplatz_technik.suchen("https://www.2dehands.be", KUERZEL, "BE", melde)
