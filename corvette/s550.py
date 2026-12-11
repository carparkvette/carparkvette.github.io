"""Prüft, ob ein Inserat ein Ford Mustang S550 mit V8 ist (Modelljahre 2015–2023):
Mustang GT 5.0 (Coyote), Bullitt, Mach 1, California Special, Shelby GT350 (5.2) und GT500 (5.2 Kompressor).

NICHT gesucht: EcoBoost (2,3 l), V6 (3,7 l), Mustang Mach-E (Elektro-SUV), der Vorgänger S197 (bis 2014)
und der Nachfolger S650 (ab Modelljahr 2024, z. B. Dark Horse).
"""
import re

from .vinjahr import modelljahr as vin_modelljahr

SICHER = "sicher"
VERMUTLICH = "vermutlich"
MODELLJAHRE = range(2015, 2024)

V8 = re.compile(r"(?<![\d.,])5[.,]0(?![\d])|\b5\.0l\b|\bgt\b|coyote|\bv-?8\b|gt ?350|gt ?500|shelby|bullitt|mach ?1\b|"
                r"(?<![\d.,])5[.,]2(?![\d])|california special|\b4[1-6]\d ?(?:hp|ps|bhp|cv|pk|hk)\b", re.I)
NEIN = re.compile(r"ecoboost|eco ?boost|(?<![\d.,])2[.,]3(?![\d])|\bv-?6\b|(?<![\d.,])3[.,]7(?![\d])|mach[- ]?e\b|"
                  r"\bs650\b|dark horse|\bs197\b|(?<![\d.,])4[.,]6(?![\d])|\b31[0-9] ?(?:hp|ps|cv|pk|hk)\b|\b2[89]\d ?(?:hp|ps|cv|pk|hk)\b", re.I)


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    if len(vin) == 17 and vin.startswith("1FA"):
        return vin_modelljahr(vin)
    return None


def variante(text: str) -> str:
    t = (text or "").lower()
    if re.search(r"gt ?500", t):
        name = "Shelby GT500"
    elif re.search(r"gt ?350", t):
        name = "Shelby GT350"
    elif re.search(r"mach ?1\b", t):
        name = "Mach 1"
    elif "bullitt" in t:
        name = "Bullitt"
    elif "california special" in t:
        name = "GT California Special"
    else:
        name = "GT 5.0"
    return f"{name} {'Cabrio' if re.search(r'convertible|cabrio|kabrio|décapotable|cabriolet', t) else 'Fastback'}"


def einstufen(titel: str = "", text: str = "", modell: str = "", vin: str = "",
              modelljahr: int | None = None, erstzulassung: int | None = None,
              hubraum_l: float | None = None, ps: int | None = None) -> tuple[str | None, str]:
    from .c5 import vin_im_text
    kopf = f"{modell} {titel}".lower()
    if "mustang" not in kopf and not re.search(r"gt ?350|gt ?500|shelby", kopf):
        return None, "kein Mustang"
    if re.search(r"mach[- ]?e\b", kopf):
        return None, "Mustang Mach-E (Elektro) – nicht gesucht"
    vin = vin or vin_im_text(f"{titel} {text}")
    vj = jahr_aus_vin(vin)
    if vj is not None and vj not in MODELLJAHRE:
        return None, f"VIN: Modelljahr {vj}"
    alles = f"{kopf} {(text or '')[:3000]}".lower()
    nein = NEIN.search(kopf)
    if nein:
        return None, f"„{nein.group(0)}“ im Titel – kein V8"
    if hubraum_l is not None and not (4.9 <= hubraum_l <= 5.3):
        return None, f"Hubraum {hubraum_l} l – kein V8"
    if ps is not None and ps < 380:
        return None, f"{ps} PS – kein V8 (EcoBoost/V6?)"
    v8 = bool(V8.search(kopf)) or (hubraum_l is not None and 4.9 <= hubraum_l <= 5.3) or (ps is not None and ps >= 400) \
        or (bool(V8.search(alles)) and not NEIN.search(alles[:1500]))
    jahr = vj or modelljahr
    quelle = "VIN" if vj else "Modelljahr"
    if not jahr:
        m = re.search(r"\b(20\d\d)\s+(?:ford\s+)?(?:mustang|shelby)", alles) \
            or re.search(r"(?:\b(?:mj|my|modelljahr|model\s*year|baujahr|bj\.?)\s*:?\s*)(20\d\d)\b", alles)
        if m:
            jahr, quelle = int(m.group(1)), "Jahr im Text"
    if jahr:
        if jahr not in MODELLJAHRE:
            return None, f"{quelle} {jahr} – kein S550"
        if v8:
            return SICHER, f"{quelle} {jahr}, V8"
        return None, f"{quelle} {jahr}, aber kein V8-Hinweis (EcoBoost?)"
    if erstzulassung:
        # Europa: EZ kann ein Jahr nach dem Modelljahr liegen; S650 kam 2024
        if 2015 <= erstzulassung <= 2024 and v8:
            if erstzulassung == 2024 and not re.search(r"\bs550\b|bullitt|mach ?1\b|gt ?350", alles):
                return VERMUTLICH, "Erstzulassung 2024: S550 oder schon S650? Bitte prüfen"
            return (SICHER if V8.search(kopf) else VERMUTLICH), f"Erstzulassung {erstzulassung}, V8"
        return None, f"Erstzulassung {erstzulassung} – kein S550 V8 belegt"
    return None, "kein Modelljahr/keine Erstzulassung"
