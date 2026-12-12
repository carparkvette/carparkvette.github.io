"""Seiten-Modul für CarSwitch (Vereinigte Arabische Emirate).
Technik: JSON-LD auf den Trefferseiten (_jsonld_technik.py).
Fehlt ein Modell, zeigt die Seite andere Autos – die fallen durch die normale Modellprüfung."""
from .. import profile
from . import _jsonld_technik
from .werkzeug import SeitenFehler, Uebersprungen

NAME = "CarSwitch (Emirate)"
KUERZEL = "carswitch"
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
            funde = _jsonld_technik.suchen(lambda n: f"https://carswitch.com/uae/used-cars/{pfad}" + (f"?page={n}" if n > 1 else ""),
                                           KUERZEL, "AE", "AED", melde, max_seiten=2)
        except SeitenFehler as f:
            raise

        alle.update({f.schluessel: f for f in funde})
    return list(alle.values())
