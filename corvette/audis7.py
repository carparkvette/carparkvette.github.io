"""Prüft, ob ein Inserat ein Audi S7 C7 ist (Typ 4G8, 2012–2018, 4.0 TFSI V8 mit 420 bzw. 450 PS,
nur Sportback).

NICHT gesucht: S7 C8 (ab 2019, in Europa Diesel), RS7, A7 (auch nicht mit S7-Optik).
Technik wie beim S6 C7 (gleicher Motor) – siehe audis6.py.
"""
import re

from .audis4s5 import OPTIK, zu_schwach

SICHER = "sicher"
VERMUTLICH = "vermutlich"
MODELLJAHRE = range(2012, 2019)

S7 = re.compile(r"(?<![a-z0-9/&])s\s?7(?![0-9a-z]|-t[üu]r|-gang|\s?-?gang|\s?edge|\s?active)", re.I)
FREMD = re.compile(r"mercedes|\bamg\b|\bmini\b|\bbmw\b|samsung|galaxy|porsche|skoda|seat\b|\bvw\b|volkswagen|ankauf|wir kaufen|kaufe\b|fiat|opel|peugeot|citro[eë]n|renault|dacia|\bkia\b|hyundai|toyota|nissan|honda|mazda|ford|volvo|chevrolet|lancia|alfa|jeep|suzuki|mitsubishi|subaru|tesla|lexus", re.I)
TEILE = re.compile(r"\b(?:ersatzteile|teileträger|teilespender|nur teile|ausschlacht\w*|náhradní díly|na diely|na díly|diely|díly|części|czesci|части|двигател|motor\s+(?:komplett|defekt)|getriebe\s+(?:komplett|defekt)|splitter|diffu[sz]e?r|diffusor|sukně|spoilerlippe)\b"
                   r"|^\W*(?:alu\s?)?(?:felgen|räder|kompletträder|kola|disky|reifen|wheels|rims|interi[eé]r|kožený|sitze|stoßstange|zderzak)\b", re.I)

RS7 = re.compile(r"\brs\s?7\b", re.I)
FALSCH = re.compile(r"\bc8\b|\b4k\b|\btdi\b|diesel|\b2[.,]9\b|\ba7\s+(?!.*\bs7\b)", re.I)
PASST = re.compile(r"4[.,]0\s?(?:v8\s?)?t?fsi|\bc7\b|\b4g8?\b|\b(?:420|450)\s?(?:ps|hp|cv|k)\b|\b(?:309|331)\s?kw", re.I)


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    # Audi-VINs (WAU/WUA): 10. Stelle = Modelljahr (in Europa oft "Z" = nicht belegt)
    if len(vin) == 17 and vin[:3] in ("WAU", "WUA", "WA1"):
        return {"C": 2012, "D": 2013, "E": 2014, "F": 2015, "G": 2016, "H": 2017, "J": 2018, "K": 2019,
                "B": 2011, "A": 2010}.get(vin[9])
    return None


def variante(text: str) -> str:
    return "S7 Sportback"


def einstufen(titel="", text="", modell="", vin="", modelljahr=None, erstzulassung=None, hubraum_l=None, ps=None):
    kopf = f"{modell} {titel}"
    if not S7.search(kopf):
        return None, "kein S7 im Titel"
    if FREMD.search(kopf):
        return None, "andere Marke / Ankauf"
    if not re.search(r"audi", f"{kopf} {(text or '')[:2000]}", re.I):
        return None, "kein Audi erkennbar"
    if TEILE.search(titel or ""):
        return None, "Teile-Anzeige"
    if OPTIK.search(kopf):
        return None, "A7 mit S7-Optik/Umbau"
    schwach = zu_schwach(titel, text, ps, 380, 400)
    if schwach:
        return None, schwach
    if re.search(r"\ba\s?7\b", kopf, re.I) and not PASST.search(kopf) and not re.search(r"v8\b", kopf, re.I):
        return None, "A7 ohne 4.0 V8 im Titel – eher A7 mit S7-Optik"
    if RS7.search(kopf) and not re.search(r"(?<!r)\bs7\b", kopf, re.I):
        return None, "RS7 – nicht gesucht"
    f = FALSCH.search(kopf)
    if f:
        return None, f"„{f.group(0)}“ – andere Generation/Motor"
    if hubraum_l is not None and not (3.9 <= hubraum_l <= 4.1):
        return None, f"Hubraum {hubraum_l} l – kein 4.0 TFSI"
    if ps is not None and (ps < 400 or ps > 480):
        return None, f"{ps} PS – kein S7 C7 (420/450 PS)"
    vj = jahr_aus_vin(vin)
    jahr = modelljahr or vj or erstzulassung
    quelle = "Modelljahr" if modelljahr else "VIN" if vj else "Erstzulassung"
    if not jahr:
        alles = f"{kopf} {(text or '')[:2000]}"
        if PASST.search(alles):
            return VERMUTLICH, "C7/4.0 TFSI laut Text, aber kein Baujahr"
        return None, "kein Baujahr"
    if jahr not in MODELLJAHRE:
        return None, f"{quelle} {jahr} – außerhalb 2012–2018"
    return SICHER, f"S7, {quelle} {jahr}"
