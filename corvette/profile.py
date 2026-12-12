"""Die gesuchten Autos ("Suchprofile"). Jedes Profil hat seine eigene Erkennung,
eigene Baujahre für die Suchseiten und eigene Voreinstellungen in der Übersicht.

Welche Profile aktiv sind, steht in einstellungen.py (AKTIVE_PROFILE).
"""
import re
import threading
import types
from dataclasses import dataclass, field

import sys

from . import audis4s5, audis6, audis7, bmw5, c5, c6, c7z06, s197, s550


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
    "s550": Profil(
        id="s550", name="Ford Mustang S550 V8 (2015–2023)", kurz="Mustang S550", modelljahre=range(2015, 2024),
        einstufen=s550.einstufen, jahr_aus_vin=s550.jahr_aus_vin, such_jahre=(2015, 2024), kw_min=280,
        familie="mustang",
    ),
    "bmw5f": Profil(
        id="bmw5f", name="BMW 535i F10/F11 Facelift (2013–2017)", kurz="535 F10 LCI", modelljahre=range(2013, 2018),
        einstufen=bmw5.einstufen_f, jahr_aus_vin=bmw5.jahr_aus_vin, such_jahre=(2013, 2017), kw_min=220,
        versicherungsauktionen=False, familie="bmw5",
    ),
    "bmw5g": Profil(
        id="bmw5g", name="BMW 540i G30/G31 (2017–2023)", kurz="540i G30", modelljahre=range(2017, 2024),
        einstufen=bmw5.einstufen_g, jahr_aus_vin=bmw5.jahr_aus_vin, such_jahre=(2017, 2023), kw_min=245,
        versicherungsauktionen=False, familie="bmw5",
    ),
    "bmw5d": Profil(
        id="bmw5d", name="BMW F10/F11 530d / 535d / M550d (2010–2017)", kurz="F10 Diesel", modelljahre=range(2010, 2018),
        einstufen=bmw5.einstufen_d, jahr_aus_vin=bmw5.jahr_aus_vin, such_jahre=(2010, 2017), kw_min=175,
        versicherungsauktionen=False, familie="bmw5",
    ),
    "s6c7": Profil(
        id="s6c7", name="Audi S6 C7 4.0 TFSI (2012–2018)", kurz="S6 C7", modelljahre=range(2012, 2019),
        einstufen=audis6.einstufen, jahr_aus_vin=audis6.jahr_aus_vin, such_jahre=(2012, 2018), kw_min=300,
        versicherungsauktionen=False, familie="audis6",
    ),
    "s7c7": Profil(
        id="s7c7", name="Audi S7 C7 4.0 TFSI (2012–2018)", kurz="S7 C7", modelljahre=range(2012, 2019),
        einstufen=audis7.einstufen, jahr_aus_vin=audis7.jahr_aus_vin, such_jahre=(2012, 2018), kw_min=300,
        versicherungsauktionen=False, familie="audis7",
    ),
    "s4b8": Profil(
        id="s4b8", name="Audi S4 B8 / B8.5 Facelift 3.0 TFSI (2009–2016)", kurz="S4 B8", modelljahre=range(2009, 2017),
        einstufen=audis4s5.einstufen_s4b8, jahr_aus_vin=audis4s5.jahr_aus_vin, such_jahre=(2009, 2016), kw_min=240,
        versicherungsauktionen=False, familie="audis4",
    ),
    "s4b5": Profil(
        id="s4b5", name="Audi S4 B5 2.7 V6 Biturbo (1997–2002)", kurz="S4 B5", modelljahre=range(1997, 2004),
        einstufen=audis4s5.einstufen_s4b5, jahr_aus_vin=audis4s5.jahr_aus_vin, such_jahre=(1997, 2003), kw_min=180,
        versicherungsauktionen=False, familie="audis4",
    ),
    "s4b9": Profil(
        id="s4b9", name="Audi S4 B9 (ab 2016)", kurz="S4 B9", modelljahre=range(2016, 2026),
        einstufen=audis4s5.einstufen_s4b9, jahr_aus_vin=audis4s5.jahr_aus_vin, such_jahre=(2016, 2025), kw_min=240,
        versicherungsauktionen=False, familie="audis4",
    ),
    "s5_8t": Profil(
        id="s5_8t", name="Audi S5 8T V8/V6 + Facelift (2007–2016)", kurz="S5 8T", modelljahre=range(2007, 2017),
        einstufen=audis4s5.einstufen_s5_8t, jahr_aus_vin=audis4s5.jahr_aus_vin, such_jahre=(2007, 2016), kw_min=240,
        versicherungsauktionen=False, familie="audis5",
    ),
    "s5b9": Profil(
        id="s5b9", name="Audi S5 B9 (ab 2016)", kurz="S5 B9", modelljahre=range(2016, 2026),
        einstufen=audis4s5.einstufen_s5b9, jahr_aus_vin=audis4s5.jahr_aus_vin, such_jahre=(2016, 2025), kw_min=240,
        versicherungsauktionen=False, familie="audis5",
    ),
}

# Fahrzeugfamilien: Jede Suchseite läuft einmal pro Familie (Corvette, Mustang).
FAMILIEN = {
    "corvette": {"marke": "chevrolet", "modell": "corvette", "Marke": "Chevrolet", "Modell": "Corvette",
                 "MARKE": "CHEVROLET", "MODELL": "CORVETTE", "voll": "Chevrolet Corvette",
                 "titel": r"corvette|\bc[5-7]\b|\bz06\b", "modell@carvago": "", "as24": ["16380|||", "19|1689||"],
                 "atca_mmmv": "19|||", "atca_cat": "ma19gr200239"},
    "mustang": {"marke": "ford", "modell": "mustang", "Marke": "Ford", "Modell": "Mustang",
                "MARKE": "FORD", "MODELL": "MUSTANG", "voll": "Ford Mustang",
                "titel": r"mustang|\bboss ?302\b|\bgt ?[35]00\b|\bshelby\b|\bbullitt\b", "as24": ["29|2149||"],
                "atca_mmmv": "29|||", "atca_cat": "ma29gr2149"},
    "audis6": {"marke": "audi", "modell": "s6", "Marke": "Audi", "Modell": "S6", "MARKE": "AUDI", "MODELL": "S6", "voll": "Audi S6",
               "titel": r"(?<![a-z0-9])s\s?6(?![0-9])",
               "ohne_seiten": {"tcv", "sbtjapan", "carsensor", "goonetex", "carfromjapan", "picknbuy24", "pickles", "streetside", "corvettemike", "vettefinders", "corvettetrader", "proteam", "classictrader", "mobilede", "bringatrailer"},
               "modell@autobazar": "s6", "modell@hasznaltauto": "s6", "modell@gaspedaal": "s6",
               # Nordische Seiten: "s6" allein findet tausende Handys/Teile
               "suchwoerter@finn": ["audi s6"], "suchwoerter@blocket": ["audi s6"], "suchwoerter@dba": ["audi s6"],
               "Modell@uscartrader": "S6"},
    "audis7": {"marke": "audi", "modell": "s7", "Marke": "Audi", "Modell": "S7", "MARKE": "AUDI", "MODELL": "S7", "voll": "Audi S7",
               "titel": r"(?<![a-z0-9])s\s?7(?![0-9])",
               "ohne_seiten": {"tcv", "sbtjapan", "carsensor", "goonetex", "carfromjapan", "picknbuy24", "pickles", "streetside", "corvettemike", "vettefinders", "corvettetrader", "proteam", "classictrader", "mobilede", "bringatrailer"},
               "modell@autobazar": "s7", "modell@hasznaltauto": "s7", "modell@gaspedaal": "s7",
               "suchwoerter@finn": ["audi s7"], "suchwoerter@blocket": ["audi s7"], "suchwoerter@dba": ["audi s7"],
               "Modell@uscartrader": "S7"},
    "audis4": {"marke": "audi", "modell": "s4", "Marke": "Audi", "Modell": "S4", "MARKE": "AUDI", "MODELL": "S4", "voll": "Audi S4",
               "titel": r"(?<![a-z0-9])s\s?4(?![0-9])",
               "ohne_seiten": {"tcv", "sbtjapan", "carsensor", "goonetex", "carfromjapan", "picknbuy24", "pickles", "streetside", "corvettemike", "vettefinders", "corvettetrader", "proteam", "classictrader", "mobilede", "bringatrailer"},
               "modell@autobazar": "s4", "modell@hasznaltauto": "s4", "modell@gaspedaal": "s4",
               "suchwoerter@finn": ["audi s4"], "suchwoerter@blocket": ["audi s4"], "suchwoerter@dba": ["audi s4"],
               "Modell@uscartrader": "S4"},
    "audis5": {"marke": "audi", "modell": "s5", "Marke": "Audi", "Modell": "S5", "MARKE": "AUDI", "MODELL": "S5", "voll": "Audi S5",
               "titel": r"(?<![a-z0-9])s\s?5(?![0-9])",
               "ohne_seiten": {"tcv", "sbtjapan", "carsensor", "goonetex", "carfromjapan", "picknbuy24", "pickles", "streetside", "corvettemike", "vettefinders", "corvettetrader", "proteam", "classictrader", "mobilede", "bringatrailer"},
               "modell@autobazar": "s5", "modell@hasznaltauto": "s5", "modell@gaspedaal": "s5",
               "suchwoerter@finn": ["audi s5"], "suchwoerter@blocket": ["audi s5"], "suchwoerter@dba": ["audi s5"],
               "Modell@uscartrader": "S5"},
    # BMW 5er: viele Seiten nennen den 5er anders – "modell@<kuerzel>" überschreibt den Wert für eine Seite.
    # Fehlt ein Wert, wird die Seite für BMW übersprungen (siehe F()).
    "bmw5": {"marke": "bmw", "modell": "5er", "Marke": "BMW", "Modell": "5er", "MARKE": "BMW", "voll": "BMW 5er",
             "titel": r"\bbmw\b.{0,20}\bm?5(?:30|35|40|50)\b(?![.,]\d)|\bm?5(?:30|35|50)\s?(?:d|xd)\b|\bm550\s?d|\b53[5]\s?(?:[id]|xi|xd)\b|\b535(?:i|d)?\s?x[- ]?drive|\b540\s?i\b|\b540i?\s?x[- ]?drive|\b5(?:35|40)ia\b",
             "suchwoerter": ["535i", "540i", "530d", "535d", "M550d"],
             # Versicherungsauktionen/Japan ohne 5er-Kennungen; USA-Händler über uscartrader ("5 Series")
             "Modell@uscartrader": "5 Series", "Modell@hagerty": "5 Series", "modell@dupont": "5-series", "modell@mercadolibre": "serie-5", "modell@mercadolibre_ar": "serie-5", "modell@mercadolibre_cl": "serie-5", "modell@mercadolibre_uy": "serie-5", "modell@tipcars": "rada-5", "modell@picknbuy24": "5 series", "modell@viabovag": "5-serie", "modell@kavak": "serie-5", "modell@truecar": "5-series", "modell@cochesnet": "serie-5", "modell@iseecars": "5-series",
             "ohne_seiten": {"iaai", "copart", "copart_ca", "autotraderca", "bringatrailer", "classiccars",
                             "tcv", "sbtjapan", "carsensor", "goonetex", "carfromjapan", "picknbuy24", "pickles", "streetside", "corvettemike",
                             "classictrader", "mobilede", "pistonheads", "autoria", "vettefinders", "corvettetrader", "proteam", "exchangeandmart", "carscoza"},  # Classic Trader: nur Klassiker; mobile.de: nur über Suchauftrags-Mails
             "modell@otomoto": "seria-5/q-{wort}", "modell@autovit": "seria-5/q-{wort}", "modell@standvirtual": "serie-5/q-{wort}",
             "modell@autobazar": "rad-5", "modell@sauto": "rada-5", "modell@hasznaltauto": "5-os_sorozat",
             "modell@gaspedaal": "5-serie", "modell@autotrack": "5-serie", "modell@biltorvet": "5-serie", "modell@bilhandel": "5-serie", "modell@autotalli": "5-sarja", "modell@gratka": "seria-5",
             # Seiten, die 535 / 540 als eigenes Modell führen: je einmal durchsuchen
             "suchwoerter@mobilebg": ["530", "535", "540", "550"], "modell@mobilebg": "{wort}",
             "suchwoerter@polovni": ["530", "535", "540", "550"], "modell@polovni": "{wort}",
             "suchwoerter@sscom": ["530", "535", "540", "550"], "modell@sscom": "{wort}",
             "suchwoerter@autobg": ["530", "535", "540", "550"], "modell@autobg": "{wort}",
             "suchwoerter@bytbil": ["530", "535", "540", "550"], "Modell@bytbil": "{wort}",
             "suchwoerter@carvago": ["530", "535", "540", "550"], "modell@carvago": "{wort}",
             "suchwoerter@automobile_it": ["530", "535", "540", "550"], "modell@automobile_it": "{wort}",
             "suchwoerter@autoplius": ["530", "535", "540", "550"], "modell@autoplius": "{wort}",
             "modell@paruvendu": "serie-5",
             "suchwoerter@autogidas": ["530", "535", "540", "550"], "Modell@autogidas": "{wort}"},
}
# FAMILIE: wird während der Suche gesetzt; None = alle Profile (z. B. für die Übersicht)
# SUCHWORT: bei Freitext-Seiten das gerade gesuchte Wort (BMW: "535i" …); F("modell") liefert es dann
# Beide gelten je Thread – so können mehrere Seiten gleichzeitig durchsucht werden (profile.FAMILIE = … wie bisher).
_T = threading.local()


def _fam():
    return getattr(_T, "familie", None)


def _wort():
    return getattr(_T, "suchwort", None)


class _Modul(types.ModuleType):
    FAMILIE = property(lambda s: _fam(), lambda s, v: setattr(_T, "familie", v))
    SUCHWORT = property(lambda s: _wort(), lambda s, v: setattr(_T, "suchwort", v))


sys.modules[__name__].__class__ = _Modul


def F(schluessel: str):
    """Wert der gerade durchsuchten Fahrzeugfamilie, z. B. F("modell") -> "corvette" / "mustang".

    Eine Seite kann einen eigenen Wert haben: "modell@otomoto" gilt nur für otomoto.py.
    Fehlt der Wert für eine Familie ganz, wird die Seite für diese Familie übersprungen."""
    werte = FAMILIEN[_fam() or "corvette"]
    seite = sys._getframe(1).f_globals.get("__name__", "").rsplit(".", 1)[-1]
    if f"{schluessel}@{seite}" in werte:
        wert = werte[f"{schluessel}@{seite}"]
        return wert.format(wort=_wort() or "") if isinstance(wert, str) and "{wort}" in wert else wert
    if _wort() and schluessel == "modell":
        return _wort()
    if schluessel in werte:
        return werte[schluessel]
    from .seiten.werkzeug import Uebersprungen
    raise Uebersprungen(f"für {werte.get('voll', _fam())} hier nicht eingerichtet")


def SUCHWOERTER(seite: str = "") -> list[str]:
    """Suchbegriffe für Seiten mit Freitextsuche: Corvette/Mustang = Modellname, BMW = 535i und 540i (keine Diesel)."""
    werte = FAMILIEN[_fam() or "corvette"]
    return werte.get(f"suchwoerter@{seite}") or werte.get("suchwoerter") or [werte["modell"]]


def familien() -> list[str]:
    from .einstellungen import AKTIVE_PROFILE
    return list(dict.fromkeys(PROFILE[p].familie for p in AKTIVE_PROFILE if p in PROFILE))


def aktive() -> list[Profil]:
    from .einstellungen import AKTIVE_PROFILE
    return [PROFILE[p] for p in AKTIVE_PROFILE if p in PROFILE and (_fam() is None or PROFILE[p].familie == _fam())]


def erkennen(**angaben) -> tuple[Profil | None, str | None, str]:
    """Probiert alle aktiven Profile (das strengste zuerst). Gibt (Profil, Sicherheit, Grund) zurück."""
    gruende = []
    titel = angaben.get("titel") or ""
    if _fam() == "mustang":
        if titel and re.search(r"(?i)\b(corvette|camaro|challenger|charger|mach[- ]?e|explorer|focus|fiesta|ranger|f-?150|raptor)\b", titel) \
                and not re.search(r"(?i)mustang", titel):
            return None, None, "Titel nennt ein anderes Modell"
        for p in aktive():
            sicherheit, grund = p.einstufen(**angaben)
            if sicherheit:
                return p, sicherheit, grund
            gruende.append(grund)
        return None, None, "; ".join(gruende)
    if _fam() in ("bmw5", "audis6", "audis7", "audis4", "audis5"):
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
