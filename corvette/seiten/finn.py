"""Seiten-Modul für Finn.no (Norwegen). Technik: _nordisch_technik.py"""
from . import _nordisch_technik

NAME = "Finn.no"
KUERZEL = "finn"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _nordisch_technik.suchen("https://www.finn.no", KUERZEL, "NO", melde)
