"""Seiten-Modul für OLX.pl (Polen). Technik: _olx_technik.py"""
from .. import profile
from . import _olx_technik

NAME = "OLX.pl"
KUERZEL = "olx_pl"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i


def suchen(melde=print):
    return _olx_technik.suchen(f"https://www.olx.pl/motoryzacja/samochody/{profile.F('marke')}/q-{profile.F('modell')}/",
                               KUERZEL, "PL", melde)
