"""Seiten-Modul für Bazos.cz (Tschechien). Technik: _bazos_technik.py"""
from . import _bazos_technik

NAME = "Bazoš.cz"
KUERZEL = "bazos_cz"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _bazos_technik.suchen("https://auto.bazos.cz", KUERZEL, "CZ", "CZK", melde)
