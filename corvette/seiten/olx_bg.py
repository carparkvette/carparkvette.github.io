"""Seiten-Modul für OLX.bg (Bulgarien). Technik: _olx_technik.py"""
from .. import profile
from . import _olx_technik

NAME = "OLX.bg"
KUERZEL = "olx_bg"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _olx_technik.suchen(f"https://www.olx.bg/ads/q-{profile.F('modell')}/", KUERZEL, "BG", melde)
