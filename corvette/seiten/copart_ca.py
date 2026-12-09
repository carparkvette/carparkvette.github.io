"""Seiten-Modul für Copart Kanada – gleiche Technik wie Copart USA (copart.py)."""
from . import copart

NAME = "Copart (Kanada)"
KUERZEL = "copart_ca"


def suchen(melde=print):
    return copart.suchen(melde, basis="https://www.copart.ca", kuerzel=KUERZEL)
