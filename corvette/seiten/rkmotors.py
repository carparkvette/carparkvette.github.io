"""Seiten-Modul für RK Motors (USA, Sport- und Liebhaberwagen-Händler). Technik: _jsonld_technik.py"""
from .. import profile
from . import _jsonld_technik
from .werkzeug import Uebersprungen

NAME = "RK Motors (USA)"
KUERZEL = "rkmotors"


def suchen(melde=print):
    if profile.FAMILIE not in ("corvette", "mustang"):
        raise Uebersprungen("RK Motors: nur US-Sportwagen")
    basis = f"https://www.rkmotors.com/vehicles?make={profile.F('Marke')}&model={profile.F('Modell')}"
    return _jsonld_technik.suchen(lambda n: basis + f"&page={n}", KUERZEL, "US", "USD", melde, max_seiten=10)
