"""Seiten-Modul für DBA.dk (Dänemark). Technik: _nordisch_technik.py"""
from . import _nordisch_technik

NAME = "DBA.dk"
KUERZEL = "dba"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _nordisch_technik.suchen("https://www.dba.dk", KUERZEL, "DK", melde)
