"""Seiten-Modul für Webmotors (Brasilien, größte Autobörse des Landes).
Technik: JSON-LD auf den Trefferseiten (_jsonld_technik.autos); das Baujahr steht nur in der Adresse
des Inserats (…/2022-2023/12345 = Baujahr 2022, Modelljahr 2023; oder nur …/2020/12345). Blättern mit ?page=2 …"""
import re

from .. import profile
from . import _jsonld_technik
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen, abrufen

NAME = "Webmotors (Brasilien)"
KUERZEL = "webmotors"
BASIS = "https://www.webmotors.com.br/carros/estoque/"
MAX_SEITEN = 5
PFADE = {"corvette": ["chevrolet/corvette"], "mustang": ["ford/mustang"], "bmw5": ["bmw/535i", "bmw/540i"],
         "audis4": ["audi/s4"], "audis5": ["audi/s5"], "audis6": ["audi/s6"], "audis7": ["audi/s7"]}


def suchen(melde=print):
    pfade = PFADE.get(profile.FAMILIE or "corvette")
    if not pfade:
        raise Uebersprungen("Modell auf dieser Seite nicht vorhanden")
    funde, gesehen = {}, set()
    for pfad in pfade:
        for n in range(1, MAX_SEITEN + 1):
            try:
                h = abrufen(BASIS + pfad + (f"?page={n}" if n > 1 else ""))
            except SeitenFehler:
                if not funde and n == 1:
                    raise
                raise Teilergebnis(f"Seite {n} nicht geladen", list(funde.values()))
            neu = [a for a in _jsonld_technik.autos(h) if a["link"] and a["link"] not in gesehen]
            if not neu:
                break
            for a in neu:
                gesehen.add(a["link"])
                j = re.search(r"/((?:19|20)\d\d)(?:-((?:19|20)\d\d))?/\d+/?$", a["link"])
                fz = fahrzeug_bauen(
                    quelle=KUERZEL, quell_id=a["link"].rstrip("/").rsplit("/", 1)[-1], titel=a["titel"], link=a["link"],
                    land_code="BR", preis=a["preis"], waehrung=a["waehrung"] or "BRL", km=a["km"],
                    modelljahr=int(j.group(2) or j.group(1)) if j else a["jahr"], fotos=[a["bild"]] if a["bild"] else [])
                if fz:
                    funde[fz.schluessel] = fz
    melde(f"  {len(gesehen)} Anzeigen gelesen")
    return list(funde.values())
