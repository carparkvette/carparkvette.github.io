"""Gemeinsamer Baukasten: macht aus den Rohdaten einer Seite ein Fahrzeug.

Jedes Seiten-Modul liest nur aus, was auf der Seite steht. Die C5-Prüfung,
Zustandserkennung, Euro-Umrechnung usw. passieren hier – für alle gleich.
"""
import re

from .. import profile
from ..c5 import einstufen, vin_im_text
from ..audis4s5 import variante as s4s5_variante
from ..audis6 import variante as s6_variante
from ..audis7 import variante as s7_variante
from ..bmw5 import bmw_variante
from ..fahrzeug import LAENDER, Fahrzeug
from ..waehrung import in_euro
from ..zustand import bestimme_zustand
from .werkzeug import hubraum_aus_text, jahr_aus_text, ps_aus_text


# Wörter für Ersatzteile/Zubehör in vielen Sprachen (nur im Titel geprüft)
ERSATZTEIL = re.compile(
    r"ersatzteil|\bteile\b|felge|räder|reifen|scheinwerfer|stoßstange|auspuff|sitze?\b|"
    r"\bparts?\b(?!\s+car)|\bwheels?\b|\brims?\b|\bheadlights?\b|bumper|exhaust|\bseats?\b|"
    r"díly|diely|náhradn|světl|svetl|šroub|skrut|disky|kola\b|pneu|dveře|dvere|sklo\b|chladič|"
    r"střecha|blatník|podvozek|ramena|směrovk|mlhovk|termostat|nádob|"
    r"części|felgi|opony|lampy|zderzak|onderdelen|velgen|bumper|pièces|jantes|ricambi|cerchi|"
    r"reservdel|fälgar|\bdelar\b|\bdeler\b|felger|fælg|\bdæk\b|aksel|reservedel|\bdele\b|alkatrész|felni|piese|jante|части|джанти|"
    r"modell?auto|1:18|1:24|1:43|\blego\b|poster|prospekt|katalog|brochure|schlüsselanh",
    re.I)


def zeitpunkt(wert) -> str:
    """Macht aus verschiedenen Datumsangaben eine ISO-Zeit ("" wenn unbekannt).
    Zahlen = Sekunden/Millisekunden seit 1970 (UTC)."""
    if wert in (None, "", 0):
        return ""
    from datetime import datetime, timezone
    try:
        if isinstance(wert, (int, float)) or str(wert).isdigit():
            z = float(wert)
            return datetime.fromtimestamp(z / 1000 if z > 1e11 else z, timezone.utc).isoformat(timespec="seconds")
        t = str(wert).strip().replace(" ", "T", 1).replace("Z", "+00:00")
        return datetime.fromisoformat(t).isoformat(timespec="seconds")
    except (ValueError, OverflowError, OSError):
        return ""


def fahrzeug_bauen(*, quelle: str, quell_id, titel: str, link: str, land_code: str,
                   preis=None, waehrung: str = "EUR", km=None, meilen=None, ort: str = "",
                   plz: str = "", erstzulassung: str = "", modelljahr: int | None = None,
                   modell: str = "", beschreibung: str = "", fotos=None, verkaeufer: str = "",
                   vin: str = "", lat=None, lon=None, ps=None, hubraum=None, getriebe: str = "",
                   farbe: str = "", art: str = "Festpreis", schaden: str = "",
                   clean_title: bool | None = None, haendler_link: str = "",
                   nur_c5_modell: bool = False, auktion_ende: str = "",
                   online_seit=None) -> Fahrzeug | None:
    """Gibt ein Fahrzeug zurück – oder None, wenn es keine C5 ist.

    nur_c5_modell: True, wenn die Seite selbst schon nach dem Modell "C5" gefiltert hat.
    """
    titel = re.sub(r"\s+", " ", str(titel or "")).strip()
    beschreibung = str(beschreibung or "").strip()
    # Stichwortsuchen finden auch andere Autos, die "Corvette" nur in der Beschreibung erwähnen
    if not re.search(profile.F("titel"), f"{modell} {titel}", re.I):
        return None
    # Ersatzteil- und Zubehör-Anzeigen aussortieren (nur wenn weder km noch Erstzulassung da sind,
    # damit ein ganzes Bastlerauto "zum Ausschlachten" nicht verloren geht)
    ohne_fahrzeugdaten = not km and not meilen and not erstzulassung and not modelljahr
    if ohne_fahrzeugdaten and ERSATZTEIL.search(titel):
        return None
    # Unter 3.000 € ohne km und Baujahr gibt es keine ganze C5 – das ist ein Teil/Zubehör
    preis_in_eur = in_euro(float(preis), waehrung) if preis else None
    if ohne_fahrzeugdaten and preis_in_eur is not None and preis_in_eur < 3000:
        return None
    alles = f"{modell} {titel} {beschreibung}"
    ez_jahr = jahr_aus_text(erstzulassung)
    vin = (vin or vin_im_text(alles)).upper()
    ps = ps or ps_aus_text(alles)
    hubraum = hubraum or hubraum_aus_text(f"{modell} {titel}") or hubraum_aus_text(beschreibung)

    if nur_c5_modell:
        if "c5" not in {p.id for p in profile.aktive()}:
            return None
        profil = profile.PROFILE["c5"]
        sicherheit, grund = "sicher", "von der Seite als C5 eingetragen"
        pruef = einstufen(titel=titel, modell=modell, vin=vin, modelljahr=modelljahr)
        if pruef[0] is None and ("VIN" in pruef[1] or "Modelljahr" in pruef[1]):
            return None  # VIN/Modelljahr widersprechen eindeutig
    else:
        profil, sicherheit, grund = profile.erkennen(
            titel=titel, text=beschreibung, modell=modell, vin=vin, modelljahr=modelljahr,
            erstzulassung=ez_jahr, hubraum_l=hubraum, ps=ps)
        if profil is None:
            return None

    if km is None and meilen:
        km = round(meilen * 1.609344)
    preis = float(preis) if preis else None
    zustand, zustand_grund = bestimme_zustand(f"{titel}\n{beschreibung}", clean_title, schaden)
    if zustand in profil.ohne_zustaende:
        return None  # z. B. Totalschäden bei der C7 Z06 nicht aufnehmen
    if profil.id == "s197":
        karosserie = mustang_variante(alles)
    elif profil.id == "s550":
        from ..s550 import variante as s550_variante
        karosserie = s550_variante(alles)
    elif profil.familie == "bmw5":
        karosserie = bmw_variante(alles)
    elif profil.familie == "audis6":
        karosserie = s6_variante(alles)
    elif profil.familie == "audis7":
        karosserie = s7_variante(alles)
    elif profil.familie in ("audis4", "audis5"):
        karosserie = s4s5_variante(f"{alles} {erstzulassung} {ps or ''} PS", profil.id)
    elif profil.id == "c7z06":
        karosserie = variante(re.sub(r"z[\s-]?0?6", "", alles, flags=re.I))
    else:
        karosserie = variante(alles, titel=f"{modell} {titel}")

    return Fahrzeug(
        quelle=quelle, quell_id=str(quell_id), titel=titel, link=link,
        baujahr=modelljahr or (profil.jahr_aus_vin(vin) if vin else None) or _jahr_im_titel(titel, profil)
        or (ez_jahr if ez_jahr in profil.modelljahre else None), preis=preis, waehrung=waehrung,
        preis_eur=in_euro(preis, waehrung), km=int(km) if km else None,
        land=LAENDER.get(land_code.upper(), land_code), standort=ort or "", plz=plz or "",
        verkaeufer=verkaeufer or "", zustand=zustand, zustand_details=zustand_grund, vin=vin,
        variante=karosserie, farbe=farbe or "", getriebe=getriebe or "",
        beschreibung=beschreibung[:3000], fotos=list(dict.fromkeys(f for f in (fotos or []) if f)),
        haendler_link=haendler_link, erstzulassung=erstzulassung or "",
        c5_sicherheit=sicherheit, c5_grund=grund, lat=lat, lon=lon, ps=ps, art=art,
        auktion_ende=auktion_ende or "", profil=profil.id, online_seit=zeitpunkt(online_seit),
    )


def _jahr_im_titel(titel: str, profil) -> int | None:
    jahr = jahr_aus_text(titel)
    return jahr if jahr and jahr in profil.modelljahre else None


def _c5_jahr_im_titel(titel: str) -> int | None:
    jahr = jahr_aus_text(titel)
    return jahr if jahr and 1997 <= jahr <= 2004 else None


def mustang_variante(text: str) -> str:
    """Mustang S197: Sondermodelle zuerst, sonst GT Coupé / GT Cabrio."""
    t = text.lower()
    cabrio = re.search(r"convertible|cabrio|roadster|décapotable|kabriolet|\bconv\b", t)
    if re.search(r"boss ?302", t):
        return "Boss 302" + (" Laguna Seca" if "laguna seca" in t else "")
    if re.search(r"gt ?500|shelby", t):
        return "Shelby GT500" + (" Cabrio" if cabrio else "")
    if re.search(r"california special|\bgt/?cs\b", t):
        return "GT California Special" + (" Cabrio" if cabrio else "")
    return "GT Cabrio" if cabrio else "GT Coupé"


# "Z06-Felgen", "Z06 Style", "Z06-Spoiler" … sind Zubehör, keine echte Z06
_Z06 = re.compile(r"(?<![a-z0-9])z[\s-]?0?6(?![0-9a-z])", re.I)
# im Text: Zubehör-Wörter direkt bei „Z06“ (Z06-Felgen, Z06 Style, Z06-Spoiler, Z06-Bremsen …)
_Z06_ZUBEHOER = re.compile(r"felg\w*|wheels?(?! ?(?:drive|horse|hp))|rims?|räder|style[ds]?|look|optik|replica|nachbau|tribute|clone|spoiler|wing|"
                           r"flügel|brakes?|bremse\w*|calipers?|sitze?|seats?|badges?|emblem\w*|schriftzug|haube|hood|"
                           r"stoßstange|bumper|exhaust|auspuff|intake|ansaug\w*|nocken\w*|clutch|kupplung|"
                           r"lenkrad|steering|kotflügel|fender|splitter|grill\w*|teile|parts|umbau|conversion|converted|"
                           r"\blike\b|ähnlich|springs?|federn|sway|stabi\w*|suspension|fahrwerk|felgi|kola|velgen|fälgar|jantes|cerchi|llantas", re.I)
# im Titel nur die eindeutigen Fälle
_Z06_TITEL_NEIN = re.compile(r"felg\w*|wheels?(?! ?(?:drive|horse|hp))|rims?|räder|style[ds]?|look|optik|replica|nachbau|tribute|clone|umbau|"
                             r"conversion|\blike\b|ähnlich|felgi|velgen|fälgar|jantes|cerchi|llantas", re.I)
CABRIO = re.compile(r"convertible|cabrio|roadster|spider|décapotable|cabriolet|kabriolet|\bcab\b|\bconv\b", re.I)


def ist_z06(titel: str, text: str = "") -> bool:
    """Echte Z06? „Z06“ im Titel oder in der Beschreibung – aber nicht, wenn direkt davor/dahinter
    ein Zubehör-Wort steht (Z06-Felgen, Z06 Style, Z06-Spoiler, Z06-Bremsen …)."""
    for quelle, nein, weite in ((titel or "", _Z06_TITEL_NEIN, 15), ((text or "")[:3000], _Z06_ZUBEHOER, 18)):
        for m in _Z06.finditer(quelle):
            # Zubehör-Wort, das innerhalb der Weite beginnt (Rest des Textes bleibt für "wheel horsepower" sichtbar)
            zubehoer = any(z.start() <= m.end() + weite
                           for z in [nein.search(quelle, max(0, m.start() - weite))] if z)
            if not zubehoer:
                return True
    return False


def variante(text: str, titel: str | None = None) -> str:
    """titel getrennt angeben, dann zählt „Z06“ im Text nur ohne Zubehör-Wort; C5/C6 Z06 gab es nie als Cabrio."""
    t = text.lower()
    cabrio = CABRIO.search(t)
    z06 = ist_z06(titel, text) if titel is not None else ("z06" in t)
    if z06 and not (cabrio and titel is not None):
        return "Z06"
    if re.search(r"\bzr-?1\b", t):
        return "ZR1"
    if "grand sport" in t:
        return "Grand Sport" + (" Cabrio" if re.search(r"convertible|cabrio|roadster", t) else "")
    if re.search(r"convertible|cabrio|roadster|spider|décapotable|cabriolet|kabriolet|\bcab\b|\bconv\b", t):
        return "Cabrio"
    if re.search(r"hardtop|fixed roof|\bfrc\b", t):
        return "Hardtop"
    return "Coupé (Targa)"
