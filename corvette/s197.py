"""Prüft, ob ein Inserat ein Ford Mustang S197 mit 5,0-Liter-V8 ist (Modelljahre 2011–2014:
Mustang GT, GT California Special, Boss 302 – dazu der Shelby GT500 mit 5,4/5,8 l).

NICHT gesucht: der 4,6-l-V8 (2005–2010), alle V6 (3,7 l / 4,0 l) und der Nachfolger S550 (ab 2015),
den es in Europa auch mit 5,0 l gibt – darum zählt eine Erstzulassung ab 2015 nur mit Beleg.

Die erste zutreffende Regel entscheidet:
  1. Fahrgestellnummer (VIN): 10. Stelle = Modelljahr, 8. Stelle = Motor     -> sicher / kein S197-V8
  2. US-Modelljahr bekannt + V8-Hinweis                                     -> sicher
  3. Ausschlüsse im Titel/Text: V6, 4,6 l, EcoBoost, S550-Begriffe          -> kein Treffer
  4. Modelljahr im Text ("2013 Mustang GT") + V8-Hinweis                     -> sicher
  5. Erstzulassung 2010–2014 + 5,0-l-/GT-Hinweis                             -> vermutlich
"""
import re

from .vinjahr import modelljahr

SICHER = "sicher"
VERMUTLICH = "vermutlich"
MODELLJAHRE = range(2011, 2015)

VIN_JAHR = {"5": 2005, "6": 2006, "7": 2007, "8": 2008, "9": 2009, "A": 2010, "B": 2011, "C": 2012, "D": 2013,
            "E": 2014, "F": 2015, "G": 2016, "H": 2017, "J": 2018, "K": 2019}
# 8. Stelle der VIN = Motor
VIN_MOTOR_V8 = {"F": "5,0 l V8 (Coyote)", "U": "5,0 l V8 Boss 302", "S": "5,4 l V8 Shelby GT500", "J": "5,8 l V8 Shelby GT500"}
VIN_MOTOR_NEIN = {"H": "4,6 l V8", "M": "3,7 l V6", "N": "4,0 l V6", "P": "2,3 l EcoBoost"}

V8 = re.compile(r"(?<![\d.,])5[.,]0(?![\d])|\b5\.0l\b|\bgt\b|coyote|boss ?302|\bv-?8\b|gt ?500|shelby|(?<![\d.,])5[.,][48](?![\d])|"
                r"california special|\bgt/?cs\b|\b41[2-8] ?(?:hp|ps|bhp)\b|\b42[0-6] ?(?:hp|ps|bhp)\b", re.I)
NEIN = re.compile(r"\bv-?6\b|(?<![\d.,])3[.,]7(?![\d])|(?<![\d.,])4[.,]0 ?l?\b(?! ?v8)|(?<![\d.,])4[.,]6(?![\d])|ecoboost|"
                  r"(?<![\d.,])2[.,]3(?![\d])|\bs550\b|\bs650\b|mach[- ]?e\b|mach ?1|dark horse|gt ?350|bullitt|"
                  r"mustang ii\b|fastback 5[.,]0 (?:v8 )?(?:10|automatik 10)|10[- ]?gang|10[- ]?speed", re.I)


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    if len(vin) == 17 and vin.startswith("1ZV"):
        return modelljahr(vin)
    return None


def einstufen(titel: str = "", text: str = "", modell: str = "", vin: str = "",
              modelljahr: int | None = None, erstzulassung: int | None = None,
              hubraum_l: float | None = None, ps: int | None = None) -> tuple[str | None, str]:
    """Gibt (SICHER | VERMUTLICH | None, Begründung) zurück. None = kein S197 mit 5,0-l-V8."""
    from .c5 import vin_im_text
    kopf = f"{modell} {titel}".lower()
    if "mustang" not in kopf and not re.search(r"boss ?302|gt ?500|shelby", kopf):
        return None, "kein Mustang"
    vin = vin or vin_im_text(f"{titel} {text}")
    v = (vin or "").upper()
    vj = jahr_aus_vin(v)
    if vj is not None:
        if vj not in MODELLJAHRE:
            return None, f"VIN: Modelljahr {vj}"
        if v[7] in VIN_MOTOR_NEIN:
            return None, f"VIN: {VIN_MOTOR_NEIN[v[7]]}"
        if v[7] in VIN_MOTOR_V8:
            return SICHER, f"VIN {v}: Modelljahr {vj}, {VIN_MOTOR_V8[v[7]]}"

    alles = f"{kopf} {(text or '')[:3000]}".lower()
    v8 = bool(V8.search(kopf)) or bool(V8.search(alles)) or (hubraum_l is not None and 4.95 <= hubraum_l <= 5.85) \
        or (ps is not None and ps >= 400)
    nein_kopf = NEIN.search(kopf)
    if hubraum_l is not None and (hubraum_l < 4.9 or hubraum_l > 5.9):
        return None, f"Hubraum {hubraum_l} l – kein 5,0-l-V8"
    if nein_kopf:
        return None, f"„{nein_kopf.group(0)}“ im Titel – nicht gesucht"
    if ps is not None and ps < 380:
        return None, f"{ps} PS – kein 5,0-l-V8"

    if modelljahr:
        if modelljahr not in MODELLJAHRE:
            return None, f"Modelljahr {modelljahr} passt nicht"
        if v8 and not NEIN.search(alles[:600]):
            return SICHER, f"Modelljahr {modelljahr}, V8"
        return None, f"Modelljahr {modelljahr}, aber kein V8-Hinweis (V6?)"

    m = re.search(r"\b(20\d\d)\s+(?:ford\s+)?(?:mustang|shelby)", alles) or re.search(r"\bmustang\b[^.\n]{0,20}?\b(20\d\d)\b", kopf) \
        or re.search(r"(?:\b(?:mj|my|modelljahr|model\s*year|baujahr|bj\.?)\s*:?\s*)(20\d\d)\b", alles)
    if m:
        jahr = int(m.group(1))
        if jahr in MODELLJAHRE and v8:
            return SICHER, f"Modelljahr {jahr} im Text, V8"
        if jahr not in MODELLJAHRE and 1960 < jahr < 2030 and not erstzulassung:
            return None, f"Modelljahr {jahr} im Text"

    if NEIN.search(alles[:1500]) and not re.search(r"(?<![\d.,])5[.,]0(?![\d])|coyote|boss ?302|gt ?500", alles):
        return None, "V6/4,6 l/S550-Hinweis im Text"
    if erstzulassung:
        stark = re.search(r"(?<![\d.,])5[.,]0(?![\d])|coyote|boss ?302|gt ?500", alles) or (ps or 0) >= 400 \
            or (hubraum_l is not None and 4.95 <= hubraum_l <= 5.85)
        if erstzulassung in MODELLJAHRE and v8:
            return VERMUTLICH, f"Erstzulassung {erstzulassung}, V8"
        if erstzulassung == 2010 and stark:
            return VERMUTLICH, "Erstzulassung 2010, aber 5,0-l-Motor (frühes Modelljahr 2011)"
        return None, f"Erstzulassung {erstzulassung} – kein S197 mit 5,0 l belegt"
    return None, "kein Modelljahr/keine Erstzulassung"
