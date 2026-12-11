"""Seiten-Modul für MercadoLibre Chile. Technik wie mercadolibre.py (Mexiko)."""
from . import mercadolibre

NAME = "MercadoLibre (Chile)"
KUERZEL = "mercadolibre_cl"


def suchen(melde=print):
    return mercadolibre.suchen(melde, basis="https://autos.mercadolibre.cl", kuerzel=KUERZEL, land="CL")
