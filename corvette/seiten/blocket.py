"""Seiten-Modul für Blocket.se (Schweden). Technik: _nordisch_technik.py"""
from . import _nordisch_technik

NAME = "Blocket"
KUERZEL = "blocket"


def suchen(melde=print):
    return _nordisch_technik.suchen("https://www.blocket.se", KUERZEL, "SE", melde)
