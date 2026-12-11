"""Prüft, ob ein Inserat wirklich eine Corvette C7 Z06 ist (US-Modelljahr 2015–2019).

Ausgeschlossen werden: C7 Stingray/Grand Sport (auch mit "Z06-Optik"), ZR1, C5/C6/C8 Z06.
Kennzeichen der C7 Z06: 6,2-l-Kompressor-V8 "LT4", 650 PS (478 kW), Modelljahr 2015–2019.

Reihenfolge (erste zutreffende Regel entscheidet):
  1. Ohne "Z06" in Titel/Modell -> keine C7 Z06 (ausser VIN zeigt eindeutig LT4 + Modelljahr)
  2. "Z06-Optik/-Felgen/-Look", Grand Sport, ZR1, Stingray ohne Z06 -> nein
  3. VIN: 10. Stelle = Modelljahr (F..K = 2015..2019), 8. Stelle "6" = LT4
  4. Modelljahr bekannt, Generation im Titel (C7 / C5 / C6 / C8)
  5. Modelljahr/Erstzulassung im Text, Motor (LT4, 6.2, 650 PS)
"""
import re

from .vinjahr import modelljahr

SICHER = "sicher"
VERMUTLICH = "vermutlich"
MODELLJAHRE = range(2015, 2020)
VIN_JAHR = {"E": 2014, "F": 2015, "G": 2016, "H": 2017, "J": 2018, "K": 2019, "L": 2020,
            "1": 2001, "2": 2002, "3": 2003, "4": 2004, "5": 2005, "6": 2006, "7": 2007,
            "8": 2008, "9": 2009, "A": 2010, "B": 2011, "C": 2012, "D": 2013, "M": 2021,
            "N": 2022, "P": 2023, "R": 2024, "S": 2025}

_Z06 = re.compile(r"\bz[\s-]?0?6\b", re.I)
_NUR_OPTIK = re.compile(r"z[\s-]?0?6[\s-]*(?:style|look|optik|replica|wheels?|felgen|räder|rims|spoiler|"
                        r"splitter|body ?kit|stil|styl|bumper|stoßstange|front|side ?skirts|hood|haube)", re.I)


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    return modelljahr(vin) if len(vin) == 17 and vin.startswith("1G1Y") else None


def einstufen(titel: str = "", text: str = "", modell: str = "", vin: str = "",
              modelljahr: int | None = None, erstzulassung: int | None = None,
              hubraum_l: float | None = None, ps: int | None = None) -> tuple[str | None, str]:
    kopf = f"{modell} {titel}"
    alles = f"{kopf} {text}"
    vin = (vin or "").strip().upper()
    vj = jahr_aus_vin(vin)

    if not _Z06.search(kopf):
        # Einzige Ausnahme: VIN beweist LT4-Motor (8. Stelle "6") im C7-Modelljahr
        if vj in MODELLJAHRE and vin[7] == "6" and not re.search(r"\bzr-?1\b|grand sport", kopf, re.I):
            return SICHER, f"VIN {vin}: Modelljahr {vj}, LT4-Motor (Z06)"
        return None, "kein „Z06“ im Titel"
    if _NUR_OPTIK.search(kopf) and not re.search(r"\b(?:echte?|real|genuine|original)\s+z[\s-]?0?6\b", kopf, re.I):
        return None, "nur Z06-Optik/-Teile"
    if re.search(r"grand\s*sport|\bzr-?1\b", kopf, re.I):
        return None, "Grand Sport/ZR1"
    # C8 Z06 (ab Modelljahr 2023): "MY23…MY26", 5,5-l-LT6, in Europa 646 PS / 475 kW
    if re.search(r"\bmy ?2[0-9]\b|\bmodel ?year ?202\d|\bc8\b|\blt6\b|\b646 ?(?:ps|hp|cv|ch|pk|hk|km)\b|\b47[45] ?kw\b",
                 alles, re.I):
        return None, "C8 Z06 (ab 2023)"
    # Stingray-Pakete heißen 1LT/2LT/3LT – die Z06 hat 1LZ/2LZ/3LZ
    if re.search(r"\b[123] ?lt\b", kopf, re.I) and not re.search(r"\b[123] ?lz\b", kopf, re.I) and not re.search(
            r"supercharg|kompressor|compress|\blt-?4\b|\b6[56]\d ?(?:ps|hp|hk|cv|ch|pk|km)", alles, re.I):
        return None, "Stingray-Paket (LT) mit Z06-Teilen"

    if vj is not None:
        if vj not in MODELLJAHRE:
            return None, f"VIN: Modelljahr {vj}"
        if vin[7] not in "6":
            return None, f"VIN {vin}: kein LT4-Motor (Stingray/Grand Sport)"
        return SICHER, f"VIN {vin}: Modelljahr {vj}, LT4-Motor"

    if modelljahr:
        return (SICHER, f"Z06, Modelljahr {modelljahr}") if modelljahr in MODELLJAHRE else (None, f"Z06 aus {modelljahr}")

    gen = set(re.findall(r"(?<![a-z0-9])c([1-8])(?![0-9])", kopf.lower()))
    if "7" in gen:
        return SICHER, "„C7 Z06“ im Titel"
    if gen:
        return None, "andere Generation im Titel"

    if re.search(r"\blt-?4\b", alles, re.I):
        return SICHER, "Z06 mit LT4-Motor"
    if re.search(r"(?<![\d.,])(?:7[.,]0|5[.,]7|5[.,]5)(?![\d])|\bls[67]\b|\blt6\b|\b505 ?(?:hp|ps)|\b670 ?(?:hp|ps)", alles, re.I):
        return None, "Motor einer anderen Z06-Generation"

    m = re.search(r"\b(20[01]\d|202\d)\b", kopf) or re.search(
        r"(?:modelljahr|model ?year|baujahr|bj\.?|mj|rok v[ýy]roby|rok produkcji|bouwjaar|årsmodell|modellår)\s*:?\s*(20[0-2]\d)", alles, re.I)
    if m:
        jahr = int(m.group(1))
        return (SICHER, f"Z06, Modelljahr {jahr} im Text") if jahr in MODELLJAHRE else (None, f"Z06 aus {jahr}")

    if erstzulassung:
        if 2015 <= erstzulassung <= 2021:
            return VERMUTLICH, f"Z06, Erstzulassung {erstzulassung}"
        return None, f"Z06, Erstzulassung {erstzulassung} passt nicht"
    if ps and 652 <= ps <= 700:
        return VERMUTLICH, f"Z06 mit {ps} PS"
    if re.search(r"(?<![\d.,])6[.,]2(?![\d])|\b65\d ?(?:hp|ps|ch|pk|hk|km|le)\b|\b47[5-9] ?kw\b", alles, re.I):
        return VERMUTLICH, "Z06 mit 6,2-l-Motor / 650 PS"
    return None, "Z06, Generation unklar"
