"""Seiten-Modul für Mudah.my (Malaysia, größte Kleinanzeigen-Seite).
Technik: JSON-LD auf den Trefferseiten (_jsonld_technik.py)."""
from .. import profile
from . import _jsonld_technik
from .werkzeug import SeitenFehler, Uebersprungen

NAME = "Mudah (Malaysia)"
KUERZEL = "mudah"
# Pfad je Fahrzeugfamilie
PFADE = {'corvette': ['chevrolet/corvette'],
         'mustang': ['ford/mustang'],
         'bmw5': ['bmw/5-series'],
         'audis4': ['audi/s4'],
         'audis5': ['audi/s5'],
         'audis6': ['audi/s6'],
         'audis7': ['audi/s7']}


def suchen(melde=print):
    pfade = PFADE.get(profile.FAMILIE or "corvette")
    if not pfade:
        raise Uebersprungen("Modell auf dieser Seite nicht vorhanden")
    alle = {}
    for pfad in pfade:
        try:
            funde = _jsonld_technik.suchen(lambda n: f"https://www.mudah.my/malaysia/cars-for-sale/{pfad}" + (f"?o={n}" if n > 1 else ""),
                                           KUERZEL, "MY", "MYR", melde, max_seiten=3)
        except SeitenFehler as f:
            raise

        alle.update({f.schluessel: f for f in funde})
    return list(alle.values())
