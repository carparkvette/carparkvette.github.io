"""Seiten-Modul für MercadoLibre Argentinien. Technik wie mercadolibre.py (Mexiko)."""
from . import mercadolibre

NAME = "MercadoLibre (Argentinien)"
KUERZEL = "mercadolibre_ar"


def suchen(melde=print):
    return mercadolibre.suchen(melde, basis="https://autos.mercadolibre.com.ar", kuerzel=KUERZEL, land="AR")
