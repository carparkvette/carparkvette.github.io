"""Seiten-Modul für Standvirtual.com (Portugal). Gehört zur selben Firma wie Otomoto,
die Seite ist gleich aufgebaut – deshalb wird einfach die Otomoto-Technik benutzt."""
from .. import profile
from . import otomoto

NAME = "Standvirtual"
KUERZEL = "standvirtual"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i
BASIS = "https://www.standvirtual.com/carros"


def suchen(melde=print):
    return otomoto.suchen(melde, basis=f"{BASIS}/{profile.F('marke')}/{profile.F('modell')}", kuerzel=KUERZEL, land="PT", name=NAME)
