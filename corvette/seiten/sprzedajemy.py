"""Seiten-Modul für Sprzedajemy.pl (Polen, Kleinanzeigen). 30 Anzeigen je Seite, Blättern mit ?offset=30.
Technik: _jsonld_technik.py"""
from .. import profile
from . import _jsonld_technik

NAME = "Sprzedajemy.pl (Polen)"
KUERZEL = "sprzedajemy"


def suchen(melde=print):
    basis = f"https://sprzedajemy.pl/motoryzacja/samochody-osobowe/{profile.F('marke')}/{profile.F('modell')}"
    return _jsonld_technik.suchen(lambda n: basis + (f"?offset={30 * (n - 1)}" if n > 1 else ""), KUERZEL, "PL", "PLN", melde, max_seiten=20)
