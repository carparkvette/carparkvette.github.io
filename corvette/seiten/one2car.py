"""Seiten-Modul für One2car (Thailand).
Technik: JSON-LD auf den Trefferseiten (_jsonld_technik.py).
Sperrt nach wenigen schnellen Abrufen: darum nur EINMAL AM TAG, 45 s Pause, nur die erste Trefferseite;
bei einer Sperre Schluss bis morgen – es wird nichts umgangen."""
from .. import profile
from . import _jsonld_technik
from .werkzeug import SeitenFehler, Uebersprungen

NAME = "One2car (Thailand, 1× täglich)"
KUERZEL = "one2car"
EINMAL_AM_TAG = True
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
            funde = _jsonld_technik.suchen(lambda n: f"https://www.one2car.com/en/used-cars-for-sale/{pfad}" + (f"?page_number={n}" if n > 1 else ""),
                                           KUERZEL, "TH", "THB", melde, max_seiten=1, pause=45.0)
        except SeitenFehler as f:
            if not alle:
                raise Uebersprungen(f"heute gesperrt ({f}) – morgen wieder") from f
            break

        alle.update({f.schluessel: f for f in funde})
    return list(alle.values())
