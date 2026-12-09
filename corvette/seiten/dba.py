"""Seiten-Modul für DBA.dk (Dänemark). Technik: _nordisch_technik.py"""
from . import _nordisch_technik

NAME = "DBA.dk"
KUERZEL = "dba"


def suchen(melde=print):
    return _nordisch_technik.suchen("https://www.dba.dk", KUERZEL, "DK", melde)
