"""Die gesuchten Autos ("Suchprofile"). Jedes Profil hat seine eigene Erkennung,
eigene Baujahre für die Suchseiten und eigene Voreinstellungen in der Übersicht.

Welche Profile aktiv sind, steht in einstellungen.py (AKTIVE_PROFILE).
"""
import re
from dataclasses import dataclass, field

from . import c5, c6, c7z06


@dataclass
class Profil:
    id: str
    name: str
    kurz: str
    modelljahre: range
    einstufen: object                   # Funktion wie c5.einstufen
    jahr_aus_vin: object
    such_jahre: tuple                   # Baujahre für Seiten, die nach Jahr filtern
    ohne_zustaende: tuple = ()          # gar nicht aufnehmen (z. B. Totalschäden)
    versicherungsauktionen: bool = True  # Copart/IAAI durchsuchen?
    kw_min: int | None = None           # Leistung ab (für Seiten mit kW-Filter)
    stichworte: tuple = field(default_factory=tuple)


PROFILE = {
    "c5": Profil(
        id="c5", name="Corvette C5 (1997–2004)", kurz="C5", modelljahre=range(1997, 2005),
        einstufen=c5.einstufen, jahr_aus_vin=c5.jahr_aus_vin, such_jahre=(1997, 2004),
    ),
    "c6": Profil(
        id="c6", name="Corvette C6 (2005–2013)", kurz="C6", modelljahre=range(2005, 2014),
        einstufen=c6.einstufen, jahr_aus_vin=c6.jahr_aus_vin, such_jahre=(2005, 2013),
    ),
    "c7z06": Profil(
        id="c7z06", name="Corvette C7 Z06 (2015–2019)", kurz="C7 Z06", modelljahre=range(2015, 2020),
        einstufen=c7z06.einstufen, jahr_aus_vin=c7z06.jahr_aus_vin, such_jahre=(2015, 2019),
        ohne_zustaende=("Totalschaden / Salvage",), versicherungsauktionen=False, kw_min=440,
        stichworte=("z06",),
    ),
}


def aktive() -> list[Profil]:
    from .einstellungen import AKTIVE_PROFILE
    return [PROFILE[p] for p in AKTIVE_PROFILE if p in PROFILE]


def erkennen(**angaben) -> tuple[Profil | None, str | None, str]:
    """Probiert alle aktiven Profile (das strengste zuerst). Gibt (Profil, Sicherheit, Grund) zurück."""
    gruende = []
    titel = angaben.get("titel") or ""
    if titel and not re.search(r"(?i)corvette|vette|\bz0?6\b|\bc[5-7]\b", titel) and re.search(
            r"(?i)\b(el ?camino|caprice|camaro|chevelle|impala|nova|malibu|monte ?carlo|bel ?air|silverado|"
            r"tahoe|suburban|blazer|s-?10|c-?10|k-?10|ssr|trailblazer|cobalt|cruze|equinox|colorado|"
            r"mustang|firebird|trans ?am|gto|cadillac|f-?150|ram)\b", titel):
        return None, None, "Titel nennt ein anderes Modell"
    # C7 Z06 zuerst: braucht "Z06" im Titel und ist sehr streng – C5 danach
    for p in sorted(aktive(), key=lambda p: p.id != "c7z06"):
        sicherheit, grund = p.einstufen(**angaben)
        if sicherheit:
            return p, sicherheit, grund
        gruende.append(grund)
    return None, None, "; ".join(gruende)
