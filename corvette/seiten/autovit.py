"""Seiten-Modul für Autovit.ro (Rumänien). Gehört zur selben Firma wie Otomoto,
die Seite ist gleich aufgebaut – deshalb wird einfach die Otomoto-Technik benutzt."""
from . import otomoto

NAME = "Autovit"
KUERZEL = "autovit"
BASIS = "https://www.autovit.ro/autoturisme/chevrolet/corvette"


def suchen(melde=print):
    return otomoto.suchen(melde, basis=BASIS, kuerzel=KUERZEL, land="RO", name=NAME)
