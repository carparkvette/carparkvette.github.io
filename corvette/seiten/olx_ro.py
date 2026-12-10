"""Seiten-Modul für OLX.ro (Rumänien, enthält auch Autovit-Anzeigen). Technik: _olx_technik.py"""
from .. import profile
from . import _olx_technik

NAME = "OLX.ro"
KUERZEL = "olx_ro"


def suchen(melde=print):
    return _olx_technik.suchen(
        f"https://www.olx.ro/auto-masini-moto-ambarcatiuni/autoturisme/{profile.F('marke')}/q-{profile.F('modell')}/",
        KUERZEL, "RO", melde)
