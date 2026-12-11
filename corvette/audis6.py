"""Prüft, ob ein Inserat ein Audi S6 C7 ist (Typ 4G, 2012–2018, 4.0 TFSI V8 mit 420 bzw. 450 PS,
Limousine oder Avant).

NICHT gesucht: S6 C6 (V10, bis 2011), S6 C8 (ab 2019, in Europa Diesel), RS6, A6.
"""
import re

from .audis4s5 import OPTIK, zu_schwach

SICHER = "sicher"
VERMUTLICH = "vermutlich"
MODELLJAHRE = range(2012, 2019)

S6 = re.compile(r"(?<![a-z0-9/&])s\s?6(?![0-9a-z]|-t[üu]r|-gang|\s?-?gang)", re.I)
FREMD = re.compile(r"mercedes|\bamg\b|\bmini\b|\bbmw\b|samsung|galaxy|porsche|skoda|seat\b|\bvw\b|volkswagen|ankauf|wir kaufen|kaufe\b|fiat|opel|peugeot|citro[eë]n|renault|dacia|\bkia\b|hyundai|toyota|nissan|honda|mazda|ford|volvo|chevrolet|lancia|alfa|jeep|suzuki|mitsubishi|subaru|tesla|lexus", re.I)
TEILE = re.compile(r"\b(?:ersatzteile|teileträger|teilespender|nur teile|ausschlacht\w*|náhradní díly|na diely|na díly|diely|díly|części|czesci|части|двигател|motor\s+(?:komplett|defekt)|getriebe\s+(?:komplett|defekt)|splitter|diffu[sz]e?r|diffusor|sukně|spoilerlippe)\b"
                   r"|^\W*(?:alu\s?)?(?:felgen|räder|kompletträder|kola|disky|reifen|wheels|rims|interi[eé]r|kožený|sitze|stoßstange|zderzak)\b", re.I)

RS6 = re.compile(r"\brs\s?6\b|\brs6\b", re.I)
FALSCH = re.compile(r"\bv10\b|5[.,]2\s?(?:l|fsi)?\b|\bc6\b|\b4f\b|\bc8\b|\b4k\b|\btdi\b|diesel|\bc5\b|\bs6\s?plus\b|"
                    r"\b4[.,]2\b|\bc4\b|\ba6\s+(?!.*\bs6\b)", re.I)
PASST = re.compile(r"4[.,]0\s?(?:v8\s?)?t?fsi|\bc7\b|\b4g\b|\b(?:420|450)\s?(?:ps|hp|cv|k)\b|\b(?:309|331)\s?kw", re.I)


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    # Audi-VINs (WAU/WUA): 10. Stelle = Modelljahr (in Europa oft "Z" = nicht belegt)
    if len(vin) == 17 and vin[:3] in ("WAU", "WUA", "WA1"):
        return {"C": 2012, "D": 2013, "E": 2014, "F": 2015, "G": 2016, "H": 2017, "J": 2018, "K": 2019,
                "B": 2011, "A": 2010}.get(vin[9])
    return None


def variante(text: str) -> str:
    t = (text or "").lower()
    avant = re.search(r"avant|kombi|combi|estate|wagon|\bsw\b|break|karavan|universal|touring", t)
    return "S6 Avant" if avant else "S6 Limousine"


def einstufen(titel="", text="", modell="", vin="", modelljahr=None, erstzulassung=None, hubraum_l=None, ps=None):
    kopf = f"{modell} {titel}"
    if not S6.search(kopf):
        return None, "kein S6 im Titel"
    if FREMD.search(kopf):
        return None, "andere Marke / Ankauf"
    if not re.search(r"audi", f"{kopf} {(text or '')[:2000]}", re.I):
        return None, "kein Audi erkennbar"
    if TEILE.search(titel or ""):
        return None, "Teile-Anzeige"
    if OPTIK.search(kopf):
        return None, "A6 mit S6-Optik/Umbau"
    schwach = zu_schwach(titel, text, ps, 380, 400)
    if schwach:
        return None, schwach
    if re.search(r"\ba\s?6\b", kopf, re.I) and not PASST.search(kopf) and not re.search(r"v8\b", kopf, re.I):
        return None, "A6 ohne 4.0 V8 im Titel – eher A6 mit S6-Optik"
    if RS6.search(kopf) and not re.search(r"(?<!r)\bs6\b", kopf, re.I):
        return None, "RS6 – nicht gesucht"
    f = FALSCH.search(kopf)
    if f:
        return None, f"„{f.group(0)}“ – andere Generation/Motor"
    if hubraum_l is not None and not (3.9 <= hubraum_l <= 4.1):
        return None, f"Hubraum {hubraum_l} l – kein 4.0 TFSI"
    if ps is not None and (ps < 400 or ps > 480):
        return None, f"{ps} PS – kein S6 C7 (420/450 PS)"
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
    return SICHER, f"S6, {quelle} {jahr}"
