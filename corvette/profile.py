"""Die gesuchten Autos ("Suchprofile"). Jedes Profil hat seine eigene Erkennung,
eigene Baujahre für die Suchseiten und eigene Voreinstellungen in der Übersicht.

Welche Profile aktiv sind, steht in einstellungen.py (AKTIVE_PROFILE).
"""
import re
from dataclasses import dataclass, field

from . import c5, c6, c7z06, s197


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
    familie: str = "corvette"            # welche Fahrzeugfamilie (Marke/Modell auf den Suchseiten)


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
    "s197": Profil(
        id="s197", name="Ford Mustang S197 5.0 V8 (2011–2014)", kurz="Mustang", modelljahre=range(2011, 2015),
        einstufen=s197.einstufen, jahr_aus_vin=s197.jahr_aus_vin, such_jahre=(2010, 2014), kw_min=290,
        familie="mustang",
    ),
}

# Fahrzeugfamilien: Jede Suchseite läuft einmal pro Familie (Corvette, Mustang).
FAMILIEN = {
    "corvette": {"marke": "chevrolet", "modell": "corvette", "Marke": "Chevrolet", "Modell": "Corvette",
                 "MARKE": "CHEVROLET", "MODELL": "CORVETTE", "voll": "Chevrolet Corvette",
                 "titel": r"corvette|\bc[5-7]\b|\bz06\b", "as24": ["16380|||", "19|1689||"],
                 "atca_mmmv": "19|||", "atca_cat": "ma19gr200239"},
    "mustang": {"marke": "ford", "modell": "mustang", "Marke": "Ford", "Modell": "Mustang",
                "MARKE": "FORD", "MODELL": "MUSTANG", "voll": "Ford Mustang",
                "titel": r"mustang|\bboss ?302\b|\bgt ?500\b|\bshelby\b", "as24": ["29|2149||"],
                "atca_mmmv": "29|||", "atca_cat": "ma29gr2149"},
}
FAMILIE = None   # wird während der Suche gesetzt; None = alle Profile (z. B. für die Übersicht)


def F(schluessel: str) -> str:
    """Wert der gerade durchsuchten Fahrzeugfamilie, z. B. F("modell") -> "corvette" / "mustang"."""
    return FAMILIEN[FAMILIE or "corvette"][schluessel]


def familien() -> list[str]:
    from .einstellungen import AKTIVE_PROFILE
    return list(dict.fromkeys(PROFILE[p].familie for p in AKTIVE_PROFILE if p in PROFILE))


def aktive() -> list[Profil]:
    from .einstellungen import AKTIVE_PROFILE
    return [PROFILE[p] for p in AKTIVE_PROFILE if p in PROFILE and (FAMILIE is None or PROFILE[p].familie == FAMILIE)]


def erkennen(**angaben) -> tuple[Profil | None, str | None, str]:
    """Probiert alle aktiven Profile (das strengste zuerst). Gibt (Profil, Sicherheit, Grund) zurück."""
    gruende = []
    titel = angaben.get("titel") or ""
    if FAMILIE == "mustang":
        if titel and re.search(r"(?i)\b(corvette|camaro|challenger|charger|mach[- ]?e|explorer|focus|fiesta|ranger|f-?150|raptor)\b", titel) \
                and not re.search(r"(?i)mustang", titel):
            return None, None, "Titel nennt ein anderes Modell"
        for p in aktive():
            sicherheit, grund = p.einstufen(**angaben)
            if sicherheit:
                return p, sicherheit, grund
            gruende.append(grund)
        return None, None, "; ".join(gruende)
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
