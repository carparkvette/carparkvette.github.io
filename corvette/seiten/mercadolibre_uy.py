"""Seiten-Modul für MercadoLibre Uruguay. Technik wie mercadolibre.py (Mexiko)."""
from . import mercadolibre

NAME = "MercadoLibre (Uruguay)"
KUERZEL = "mercadolibre_uy"


def suchen(melde=print):
    return mercadolibre.suchen(melde, basis="https://autos.mercadolibre.com.uy", kuerzel=KUERZEL, land="UY")
