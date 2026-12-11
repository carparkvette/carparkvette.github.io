"""Prüft, ob ein Inserat wirklich eine Corvette C5 ist.

Entscheidend ist das US-MODELLJAHR (1997–2004), nicht die Erstzulassung.
Viele US-Importe wurden in Europa erst Jahre später zugelassen.

Reihenfolge der Prüfung (die erste zutreffende Regel entscheidet):
  1. Fahrgestellnummer (VIN), 10. Stelle = Modelljahr          -> sicher
  2. US-Modelljahr ist bekannt                                  -> sicher
  3. Generation steht im Titel/Modell ("C5" bzw. "C4", "C6" ...)  -> sicher / keine C5
  4. Motor LS1 oder LS6 genannt (gab es nur in der C5-Corvette)   -> sicher
  5. Modelljahr im Text ("2002 Corvette", "MJ 2002", "Baujahr 2002") -> sicher
  6. Erstzulassung 1997–2004                                    -> vermutlich
  7. Erstzulassung später, aber 5,7-Liter-Motor und < 395 PS      -> vermutlich (später Import)
Im Zweifel wird ein Auto lieber als "vermutlich C5" aufgenommen als übersehen.
"""
import re

from .vinjahr import modelljahr

from .einstellungen import C5_MODELLJAHRE

SICHER = "sicher"
VERMUTLICH = "vermutlich"

# 10. Stelle der VIN -> Modelljahr
VIN_JAHR = {"T": 1996, "V": 1997, "W": 1998, "X": 1999, "Y": 2000,
            "1": 2001, "2": 2002, "3": 2003, "4": 2004, "5": 2005, "6": 2006,
            "7": 2007, "8": 2008, "9": 2009, "A": 2010, "B": 2011, "C": 2012, "D": 2013, "E": 2014, "F": 2015,
            "G": 2016, "H": 2017, "J": 2018, "K": 2019, "L": 2020}


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    if len(vin) == 17 and vin.startswith("1G1Y"):  # 1G1Y = Chevrolet Corvette
        return modelljahr(vin)
    return None


def vin_im_text(text: str) -> str:
    """Findet eine Corvette-VIN irgendwo im Text."""
    m = re.search(r"\b(1G1Y[A-HJ-NPR-Z0-9]{13})\b", (text or "").upper())
    return m.group(1) if m else ""


def ist_c5(baujahr: int | None, vin: str = "", titel: str = "") -> bool:
    """Kurzform für Seiten, die das US-Modelljahr liefern."""
    return einstufen(titel=titel, vin=vin, modelljahr=baujahr)[0] is not None


def einstufen(titel: str = "", text: str = "", modell: str = "", vin: str = "",
              modelljahr: int | None = None, erstzulassung: int | None = None,
              hubraum_l: float | None = None, ps: int | None = None) -> tuple[str | None, str]:
    """Gibt (SICHER | VERMUTLICH | None, Begründung) zurück. None = keine C5."""
    vin = vin or vin_im_text(f"{titel} {text}")
    vj = jahr_aus_vin(vin)
    if vj is not None:
        return (SICHER, f"VIN {vin} = Modelljahr {vj}") if vj in C5_MODELLJAHRE else (None, "VIN: andere Generation")

    if modelljahr:
        return (SICHER, f"Modelljahr {modelljahr}") if modelljahr in C5_MODELLJAHRE else (None, "Modelljahr passt nicht")

    kopf = f"{modell} {titel}".lower()
    generationen = set(re.findall(r"(?<![a-z0-9])c([1-8])(?![0-9])", kopf))
    if "5" in generationen:
        return SICHER, "„C5“ im Titel/Modell"
    if generationen:
        return None, "andere Generation im Titel"

    alles = f"{kopf} {text}".lower()
    if re.search(r"\bls\s?[16]\b", alles):
        return SICHER, "Motor LS1/LS6 genannt"
    if re.search(r"(?<![a-z0-9])c5(?![0-9])", alles):
        return SICHER, "„C5“ in der Beschreibung"

    # Modelljahr im Text, z. B. "2002 Corvette", "MJ 2002", "Modelljahr: 2002", "model year 2002"
    # "Baujahr" in vielen Sprachen: rok výroby (CZ/SK), rok produkcji (PL), évjárat (HU),
    # an fabricatie (RO), bouwjaar (NL), année (FR), anno (IT), årsmodell (SE/NO), година (BG)
    m = re.search(r"(?:\b(?:mj|my|modelljahr|model\s*year|baujahr|bj\.?|rok\s+v[ýy]roby|rok\s+produkcji|"
                  r"évjárat|an(?:ul)?\s+fabrica[tț]iei?|bouwjaar|année|anno|årsmodell|modellår|година)"
                  r"\s*:?\s*|^\s*)((?:19|20)\d\d)\b", alles)
    if not m:
        m = re.search(r"\b((?:19|20)\d\d)\s+(?:chevrolet\s+)?corvette\b", alles)
    if not m:  # "Corvette 1979", "Chevrolet Corvette 1982" (Jahr direkt dahinter, im Titel)
        m = re.search(r"\bcorvette\s+((?:19|20)\d\d)\b", kopf)
    if m:
        jahr = int(m.group(1))
        if jahr in C5_MODELLJAHRE:
            return SICHER, f"Modelljahr {jahr} im Text"
        if 1950 < jahr < 2030:
            return None, f"Modelljahr {jahr} im Text"

    hubraum_57 = (hubraum_l is not None and 5.6 <= hubraum_l <= 5.8) or \
        bool(re.search(r"(?<![\d.,])5[.,]7(?![\d])", alles))
    andere_motoren = bool(re.search(r"(?<![\d.,])(?:6[.,][02]|7[.,]0|5[.,]5)(?![\d])|\bls[2379]\b|\blt[1245]\b|\bl98\b|\bzr-?1\b|\bstingray\b|\bgrand sport\b|\be-ray\b", alles))

    if erstzulassung:
        if erstzulassung < 1997:
            return None, f"Erstzulassung {erstzulassung} – vor der C5"
        if erstzulassung in C5_MODELLJAHRE and not andere_motoren:
            return VERMUTLICH, f"Erstzulassung {erstzulassung}"
        if hubraum_57 and not andere_motoren and (ps is None or ps < 395):
            return VERMUTLICH, f"Erstzulassung {erstzulassung}, aber 5,7-l-Motor (später Import?)"
        return None, f"Erstzulassung {erstzulassung}, keine C5-Merkmale"

    if hubraum_57 and not andere_motoren:
        return VERMUTLICH, "5,7-l-Motor, Jahr unbekannt"
    return None, "keine C5-Merkmale"
