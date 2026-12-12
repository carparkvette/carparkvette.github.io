"""Seiten-Modul für OLX Brasilien (größte Kleinanzeigen-Seite Brasiliens, privat und Händler).
Die Trefferliste steckt als Daten ("ads":[…]) in der Seite: Titel, Preis, Ort, Fotos und Eigenschaften
(Baujahr, km, Getriebe, Farbe). Blättern mit ?o=2, ?o=3 …"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen, abrufen, zahl_aus_text

NAME = "OLX (Brasilien)"
KUERZEL = "olx_br"
BASIS = "https://www.olx.com.br/autos-e-pecas/carros-vans-e-utilitarios/"
MAX_SEITEN = 5
PAUSE = 8.0   # sperrt sonst nach ~15 schnellen Abrufen kurz (403)
PFADE = {"corvette": ["gm-chevrolet/corvette"], "mustang": ["ford/mustang"], "bmw5": ["bmw/535i", "bmw/540i"],
         "audis4": ["audi/s4"], "audis5": ["audi/s5"], "audis6": ["audi/s6"], "audis7": ["audi/s7"]}


def _anzeigen(h: str) -> list[dict]:
    i = h.find('\\"ads\\":[')
    if i < 0:
        return []
    try:
        return json.JSONDecoder().raw_decode(h[i + 8:].replace('\\"', '"').replace("\\\\", "\\"))[0]
    except ValueError:
        return []


def _umwandeln(a: dict):
    e = {p.get("name"): p.get("value") for p in a.get("properties") or [] if isinstance(p, dict)}
    fotos = [b.get("original") for b in a.get("images") or [] if isinstance(b, dict) and b.get("original")]
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("listId"), titel=a.get("subject") or "", link=a.get("url") or "",
        land_code="BR", preis=zahl_aus_text(a.get("priceValue")), waehrung="BRL", km=zahl_aus_text(e.get("mileage")),
        modelljahr=zahl_aus_text(e.get("regdate")), modell=e.get("vehicle_model") or "", ort=a.get("location") or "",
        fotos=fotos[:20], getriebe=e.get("gearbox") or "", farbe=e.get("carcolor") or "",
        beschreibung=e.get("car_features") or "", verkaeufer="Händler" if a.get("professionalAd") else "Privat")


def suchen(melde=print):
    pfade = PFADE.get(profile.FAMILIE or "corvette")
    if not pfade:
        raise Uebersprungen("Modell auf dieser Seite nicht vorhanden")
    funde, gesehen = {}, set()
    for pfad in pfade:
        for n in range(1, MAX_SEITEN + 1):
            try:
                h = abrufen(BASIS + pfad + (f"?o={n}" if n > 1 else ""), pause=PAUSE)
            except SeitenFehler:
                if not funde and n == 1:
                    raise
                raise Teilergebnis(f"Seite {n} nicht geladen", list(funde.values()))
            neu = [a for a in _anzeigen(h) if a.get("listId") and a["listId"] not in gesehen]
            if not neu:
                break
            for a in neu:
                gesehen.add(a["listId"])
                fz = _umwandeln(a)
                if fz:
                    funde[fz.schluessel] = fz
    melde(f"  {len(gesehen)} Anzeigen gelesen")
    return list(funde.values())
