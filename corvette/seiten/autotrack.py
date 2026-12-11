"""Seiten-Modul für AutoTrack.nl (Niederlande, Händler- und Privatautos).

Die Trefferseiten enthalten alle Autos als schema.org-Liste (JSON-LD). Blättern geht nur bis Seite 2;
?pageSize=90 liefert die ersten 90 Autos auf einmal (mehr gibt die Seite nicht her).
Technik: _jsonld_technik.py
"""
from .. import profile
from . import _jsonld_technik

NAME = "AutoTrack (Niederlande)"
KUERZEL = "autotrack"


def suchen(melde=print):
    basis = f"https://www.autotrack.nl/aanbod/merk/{profile.F('marke')}/model/{profile.F('modell')}"
    return _jsonld_technik.suchen(lambda n: basis + "?pageSize=90", KUERZEL, "NL", "EUR", melde, max_seiten=1)
