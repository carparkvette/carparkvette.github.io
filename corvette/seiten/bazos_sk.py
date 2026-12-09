"""Seiten-Modul für Bazos.sk (Slowakei). Technik: _bazos_technik.py"""
from . import _bazos_technik

NAME = "Bazoš.sk"
KUERZEL = "bazos_sk"


def suchen(melde=print):
    return _bazos_technik.suchen("https://auto.bazos.sk", KUERZEL, "SK", "EUR", melde)
