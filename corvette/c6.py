"""Prüft, ob ein Inserat eine Corvette C6 ist (Modelljahre 2005–2013, alle Varianten:
Coupé, Cabrio, Z06, Grand Sport, ZR1, 427 …).

Gleiches Prinzip wie bei der C5 – die erste zutreffende Regel entscheidet:
  1. Fahrgestellnummer (VIN), 10. Stelle = Modelljahr               -> sicher
  2. US-Modelljahr bekannt                                           -> sicher
  3. Generation im Titel/Modell ("C6" bzw. "C5", "C7" …)             -> sicher / keine C6
  4. Motor LS2, LS3, LS7 oder LS9 genannt (C6-Motoren)               -> sicher
  5. Modelljahr im Text ("2008 Corvette", "MJ 2008")                 -> sicher
  6. Erstzulassung 2005–2013                                         -> vermutlich
  7. Erstzulassung später, aber 6,0- oder 7,0-Liter-Motor            -> vermutlich (später Import)
"""
import re

from .vinjahr import modelljahr

SICHER = "sicher"
VERMUTLICH = "vermutlich"
MODELLJAHRE = range(2005, 2014)

VIN_JAHR = {"T": 1996, "V": 1997, "W": 1998, "X": 1999, "Y": 2000, "1": 2001, "2": 2002, "3": 2003, "4": 2004, "5": 2005, "6": 2006, "7": 2007, "8": 2008, "9": 2009,
            "A": 2010, "B": 2011, "C": 2012, "D": 2013, "E": 2014, "F": 2015, "G": 2016, "H": 2017, "J": 2018, "K": 2019, "L": 2020}


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    if len(vin) == 17 and vin.startswith("1G1Y"):  # 1G1Y = Chevrolet Corvette
        return modelljahr(vin)
    return None


def einstufen(titel: str = "", text: str = "", modell: str = "", vin: str = "",
              modelljahr: int | None = None, erstzulassung: int | None = None,
              hubraum_l: float | None = None, ps: int | None = None) -> tuple[str | None, str]:
    """Gibt (SICHER | VERMUTLICH | None, Begründung) zurück. None = keine C6."""
    from .c5 import vin_im_text
    vin = vin or vin_im_text(f"{titel} {text}")
    vj = jahr_aus_vin(vin)
    if vj is not None:
        return (SICHER, f"VIN {vin} = Modelljahr {vj}") if vj in MODELLJAHRE else (None, "VIN: andere Generation")

    if modelljahr:
        return (SICHER, f"Modelljahr {modelljahr}") if modelljahr in MODELLJAHRE else (None, "Modelljahr passt nicht")

    kopf = f"{modell} {titel}".lower()
    generationen = set(re.findall(r"(?<![a-z0-9])c([1-8])(?![0-9])", kopf))
    if "6" in generationen:
        return SICHER, "„C6“ im Titel/Modell"
    if generationen:
        return None, "andere Generation im Titel"

    alles = f"{kopf} {text}".lower()
    if re.search(r"\bls\s?[2379]\b", alles) and not re.search(r"\bls\s?[16]\b|\blt[12]\b|\blt4\b", alles):
        return SICHER, "Motor LS2/LS3/LS7/LS9 genannt"
    if re.search(r"(?<![a-z0-9])c6(?![0-9])", alles):
        return SICHER, "„C6“ in der Beschreibung"

    m = re.search(r"(?:\b(?:mj|my|modelljahr|model\s*year|baujahr|bj\.?|rok\s+v[ýy]roby|rok\s+produkcji|"
                  r"évjárat|an(?:ul)?\s+fabrica[tț]iei?|bouwjaar|année|anno|årsmodell|modellår|година)"
                  r"\s*:?\s*|^\s*)((?:19|20)\d\d)\b", alles)
    if not m:
        m = re.search(r"\b((?:19|20)\d\d)\s+(?:chevrolet\s+)?corvette\b", alles)
    if not m:
        m = re.search(r"\bcorvette\s+((?:19|20)\d\d)\b", kopf)
    if m:
        jahr = int(m.group(1))
        if jahr in MODELLJAHRE:
            return SICHER, f"Modelljahr {jahr} im Text"
        if 1950 < jahr < 2030:
            return None, f"Modelljahr {jahr} im Text"

    c6_motor = (hubraum_l is not None and (5.9 <= hubraum_l <= 6.05 or 6.95 <= hubraum_l <= 7.05)) or \
        bool(re.search(r"(?<![\d.,])(?:6[.,]0|7[.,]0)(?![\d])|\b427\b", alles))
    andere = bool(re.search(r"(?<![\d.,])5[.,][57](?![\d])|\bls[16]\b|\blt[1245]\b|\bstingray\b|\be-ray\b|\bz51 .*lt[123]\b|"
                            r"\bmittelmotor|\bmid[- ]engine", alles))

    if erstzulassung:
        if erstzulassung < 2004:
            return None, f"Erstzulassung {erstzulassung} – vor der C6"
        if erstzulassung in MODELLJAHRE and not andere:
            return VERMUTLICH, f"Erstzulassung {erstzulassung}"
        if erstzulassung == 2004 and c6_motor and not andere:
            return VERMUTLICH, "Erstzulassung 2004, aber C6-Motor (frühes Modelljahr 2005)"
        if erstzulassung > 2013 and c6_motor and not andere and (ps is None or ps < 650):
            return VERMUTLICH, f"Erstzulassung {erstzulassung}, aber C6-Motor (später Import?)"
        return None, f"Erstzulassung {erstzulassung}, keine C6-Merkmale"

    if c6_motor and not andere:
        return VERMUTLICH, "6,0-/7,0-l-Motor, Jahr unbekannt"
    return None, "keine C6-Merkmale"
