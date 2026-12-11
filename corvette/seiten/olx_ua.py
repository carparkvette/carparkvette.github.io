"""Seiten-Modul für OLX.ua (Ukraine, viele US-Importe). Technik: _olx_technik.py"""
from .. import profile
from . import _olx_technik

NAME = "OLX.ua"
KUERZEL = "olx_ua"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _olx_technik.suchen(f"https://www.olx.ua/uk/transport/legkovye-avtomobili/{profile.F('marke')}/q-{profile.F('modell')}/",
                               KUERZEL, "UA", melde)
