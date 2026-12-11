"""Seiten-Modul für OLX.pt (Portugal). Technik: _olx_technik.py"""
from .. import profile
from . import _olx_technik

NAME = "OLX.pt"
KUERZEL = "olx_pt"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _olx_technik.suchen(f"https://www.olx.pt/carros-motos-e-barcos/carros/{profile.F('marke')}/q-{profile.F('modell')}/",
                               KUERZEL, "PT", melde)
