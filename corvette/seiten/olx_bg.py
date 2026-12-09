"""Seiten-Modul für OLX.bg (Bulgarien). Technik: _olx_technik.py"""
from . import _olx_technik

NAME = "OLX.bg"
KUERZEL = "olx_bg"


def suchen(melde=print):
    return _olx_technik.suchen("https://www.olx.bg/ads/q-corvette/", KUERZEL, "BG", melde)
