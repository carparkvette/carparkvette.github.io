"""Seiten-Modul für Autotalli.com (Finnland, vor allem Händlerautos).

Trefferseite /vaihtoautot/listaa/<marke>/<modell>, 30 je Seite, Blättern mit /sivu/2.
Die Autos stehen als schema.org-Liste (JSON-LD) in der Seite. Technik: _jsonld_technik.py
"""
from .. import profile
from . import _jsonld_technik

NAME = "Autotalli (Finnland)"
KUERZEL = "autotalli"


def suchen(melde=print):
    basis = f"https://www.autotalli.com/vaihtoautot/listaa/{profile.F('marke')}/{profile.F('modell')}"
    return _jsonld_technik.suchen(lambda n: basis + (f"/sivu/{n}" if n > 1 else ""), KUERZEL, "FI", "EUR", melde, max_seiten=30)
