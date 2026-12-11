"""Seiten-Modul für Biltorvet.dk (Dänemark, Händlerautos). Technik: _jsonld_technik.py"""
from .. import profile
from . import _jsonld_technik

NAME = "Biltorvet (Dänemark)"
KUERZEL = "biltorvet"


def suchen(melde=print):
    basis = f"https://www.biltorvet.dk/bil/{profile.F('marke')}/{profile.F('modell')}"
    return _jsonld_technik.suchen(lambda n: basis + (f"?side={n}" if n > 1 else ""), KUERZEL, "DK", "DKK", melde, max_seiten=15)
