"""Prüft, ob ein Inserat ein gesuchter Audi S4 oder S5 ist:

  s4b8  – S4 B8 (Typ 8K, 2009–2012, Vorfacelift) und B8.5 (Facelift, 2012–2016): 3.0 TFSI V6, 333 PS
  s4b9  – S4 B9 (Typ 8W, ab 2016): 3.0 TFSI V6 354 PS (USA/EU bis 2019) bzw. 3.0 TDI 347 PS (EU ab 2019)
  s5_8t – S5 8T (2007–2016): Coupé 2007–2011 mit 4.2 V8 (354 PS), Cabrio/Sportback und alle ab
          dem Facelift 2012 mit 3.0 TFSI V6 (333 PS)
  s5b9  – S5 B9 (Typ F5, ab 2016): wie S4 B9

Die Variante enthält Karosserie, Motor (V6/V8, TFSI/TDI) und Vorfacelift/Facelift – danach kann man filtern.
  s4b5  – S4 B5 (Typ 8D, 1997–2002): 2.7 V6 Biturbo, 265 PS – nur echte S4, keine A4-Umbauten

NICHT gesucht: S4 B6/B7 (4.2 V8, 2003–2008), RS4, RS5, A4/A5.
"""
import re

SICHER = "sicher"
VERMUTLICH = "vermutlich"

S4 = re.compile(r"(?<![a-z0-9/&])s\s?4(?![0-9a-z]|-t[üu]r|\s?-?gang)", re.I)
S5 = re.compile(r"(?<![a-z0-9/&])s\s?5(?![0-9a-z]|-t[üu]r|\s?-?gang)", re.I)
FREMD = re.compile(r"mercedes|\bamg\b|\bmini\b|cooper|\bbmw\b|samsung|galaxy|porsche|skoda|seat|\bvw\b|volkswagen|ankauf|wir kaufen|kaufe\b|fiat|opel|peugeot|citro[eë]n|renault|dacia|\bkia\b|hyundai|toyota|nissan|honda|mazda|ford|volvo|chevrolet|lancia|alfa|jeep|suzuki|mitsubishi|subaru|tesla|lexus", re.I)
TEILE = re.compile(r"\b(?:ersatzteile|teileträger|teilespender|nur teile|ausschlacht\w*|náhradní díly|na diely|na díly|diely|díly|części|czesci|части|двигател|motor\s+(?:komplett|defekt)|getriebe\s+(?:komplett|defekt)|splitter|diffu[sz]e?r|diffusor|sukně|spoilerlippe)\b"
                   r"|^\W*(?:alu\s?)?(?:felgen|räder|kompletträder|kola|disky|reifen|wheels|rims|interi[eé]r|kožený|sitze|stoßstange|zderzak)\b", re.I)

RS = re.compile(r"\brs\s?[45]\b", re.I)
B9 = re.compile(r"\bb9\b|\b8w\b|\bf5\b|\b354\s?(?:ps|hp|cv|k)\b|\b260\s?kw|\b347\s?(?:ps|hp|cv|k)\b|\b255\s?kw|(?<![a-z])tdi\b|diesel|mild[- ]?hybrid", re.I)
B8 = re.compile(r"\bb8(?:\.5)?\b|\b8k\b|\b8t\b|\b8f\b|\b333\s?(?:ps|hp|cv|k)\b|\b245\s?kw", re.I)
ALT = re.compile(r"\bb[5-7]\b|\b8e\b|\b8h\b|\b2[.,]7\s?(?:t|biturbo|bi-?turbo)|\bbiturbo\b|\b4[.,]2\b(?=.*\bs4\b)", re.I)
V8 = re.compile(r"\bv8\b|4[.,]2\s?(?:l|fsi|v8)?\b|\b354\s?(?:ps|hp)\b", re.I)
LCI = re.compile(r"facelift|\bfl\b|\bb8[.,]5\b|modellpflege|\blift\b|restyl", re.I)
AVANT = re.compile(r"avant|kombi|combi|estate|wagon|\bsw\b|break|karavan|universal", re.I)
CABRIO = re.compile(r"cabrio|convertible|roadster|kabrio|décapotable|spider", re.I)
DIESEL = re.compile(r"(?<![a-z])tdi\b|diesel|dízel|дизел|\b(?:341|347)\s?(?:ps|hp|cv|k|pk|hk)\b|\b(?:250|251|255)\s?kw\b|mild[- ]?hybrid|\bmhev\b", re.I)
SPORTBACK = re.compile(r"sportback|\bspb\b", re.I)
# "S4 Optik", "S5-Umbau", "A4 … Umbau/Look" = eigentlich ein A4/A5
OPTIK = re.compile(r"(?<![a-z0-9])s\s?[456][\s-]*(?:optik|look|umbau|style|stil|design|paket|optikpaket|innen|interieur|sitze)"
                   r"|(?<![a-z0-9])a\s?[456]\b.{0,60}\b(?:optik|look|umbau|style)\b", re.I)
KLEINMOTOR = re.compile(r"(?<![a-z0-9])a\s?[456]\b.{0,40}(?:\b1[.,][4-9]|\b2[.,]0|\b2[.,]7|\b3[.,]2|\b2[.,]8|\b3[.,]0\s?(?:tdi|bitdi))|\b(?:1[.,][4-9]|2[.,]0)\s?t?fsi\b", re.I)
PS_WERT = re.compile(r"(?<![+\d.,])(?<!\+ )(?<!mehr )(\d{2,3})\s?(?:ps|hp|bhp|cv|pk|hk|k\.s\.|к\.с\.|ch|lóerő)\b|(?<![+\d.,])(\d{2,3})\s?kw\b", re.I)


def leistungen(text: str) -> list[int]:
    """Alle PS-Angaben (kW umgerechnet) aus einem Text."""
    return [int(a) if a else round(int(b) * 1.36) for a, b in PS_WERT.findall(text or "")]


def zu_schwach(titel: str, text: str, ps, grenze: int, mindestens: int):
    """Gibt einen Grund zurück, wenn das Inserat nur Leistungen unter der Grenze nennt (z. B. A4 160 PS mit S4-Optik)."""
    if ps and 60 <= ps < grenze:
        return f"nur {ps} PS – kein echter Sportmotor"
    werte = [w for w in leistungen(f"{titel} {(text or '')[:4000]}") if 60 <= w <= 900]
    if werte and max(werte) < mindestens and any(100 <= w < grenze for w in werte):
        return f"nur {max(werte)} PS laut Inserat – kein echter Sportmotor"
    return None


def jahr_aus_vin(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    if len(vin) == 17 and vin[:3] in ("WAU", "WUA", "WA1"):
        return {"V": 1997, "W": 1998, "X": 1999, "Y": 2000, "1": 2001, "2": 2002, "3": 2003, "4": 2004,
                "7": 2007, "8": 2008, "9": 2009, "A": 2010, "B": 2011, "C": 2012, "D": 2013, "E": 2014, "F": 2015,
                "G": 2016, "H": 2017, "J": 2018, "K": 2019, "L": 2020, "M": 2021, "N": 2022, "P": 2023, "R": 2024}.get(vin[9])
    return None


def variante(text: str, profil_id: str = "") -> str:
    t = text or ""
    if profil_id.startswith("s4"):
        art = "S4 Avant" if AVANT.search(t) else "S4 Limousine"
    else:
        art = "S5 Cabrio" if CABRIO.search(t) else "S5 Sportback" if SPORTBACK.search(t) else "S5 Coupé"
    if profil_id == "s4b5":
        return f"{art} · 2.7 V6 Biturbo"
    if profil_id in ("s4b9", "s5b9"):
        motor = "V6 TDI" if re.search(r"(?<![a-z])tdi\b|diesel|347\s?(?:ps|hp)|255\s?kw", t, re.I) else "V6 TFSI"
        return f"{art} · {motor}"
    jahr = re.search(r"\b(20[01]\d)\b", t)
    fl = bool(LCI.search(t)) or bool(jahr and int(jahr.group(1)) >= 2013)
    if profil_id == "s5_8t" and V8.search(t) and not re.search(r"3[.,]0\s?(?:l\s?)?t?fsi|\bv6\b", t, re.I):
        motor = "V8"
        fl = False
    else:
        motor = "V6"
    return f"{art} · {motor} · {'Facelift' if fl else 'Vorfacelift'}"


def _jahr_aus_text(text: str) -> int | None:
    """Baujahr aus der Beschreibung: „r. v. 2008“, „rok 2009“, „Baujahr 2010“, „EZ 04/2010“, „SEDAN 2010“ …"""
    t = (text or "")[:2500]
    m = re.search(r"(?:\b(?:r\.?\s?v\.?|rok(?:u)?|baujahr|bj\.?|ez|erstzulassung|year|godina|année|anno|año|vyrobeno|"
                  r"v prevádzke od|registr\w*|r\.\s?p\.)\s*:?\s*(?:\d{1,2}[./]\s?)?)((?:19|20)\d\d)\b", t, re.I) \
        or re.search(r"\b\d{1,2}/((?:19|20)\d\d)\b", t) \
        or re.search(r"\b(?:sedan|limousine|avant|coupé|coupe|cabrio|sportback)\s+((?:19|20)\d\d)\b", t, re.I)
    if m and 1995 <= int(m.group(1)) <= 2026:
        return int(m.group(1))
    return None


def _jahr(modelljahr, vin, erstzulassung):
    vj = jahr_aus_vin(vin)
    if modelljahr:
        return modelljahr, "Modelljahr"
    if vj:
        return vj, "VIN"
    if erstzulassung:
        return erstzulassung, "Erstzulassung"
    return None, ""


def _einstufen(modell_re, generation, titel, text, modell, vin, modelljahr, erstzulassung, hubraum_l, ps):
    kopf = f"{modell} {titel}"
    name = "S4" if modell_re is S4 else "S5"
    if not modell_re.search(kopf):
        return None, f"kein {name} im Titel"
    if FREMD.search(kopf):
        return None, "andere Marke / Ankauf"
    if len(set(m.lower() for m in re.findall(r"\b(?:a[1-8]|q[2-8]|tt|s[1-8]|rs[3-7])\b", kopf, re.I))) >= 4:
        return None, "nennt viele Modelle – Ankauf/Teile"
    if not re.search(r"audi", f"{kopf} {(text or '')[:500]}", re.I):
        return None, "kein Audi erkennbar"
    if TEILE.search(titel or ""):
        return None, "Teile-Anzeige"
    if OPTIK.search(kopf):
        return None, f"A4/A5 mit {name}-Optik/Umbau"
    if KLEINMOTOR.search(kopf):
        return None, f"A4/A5 mit kleinerem Motor – kein {name}"
    schwach = zu_schwach(titel, text, ps, 300, 320)
    if schwach:
        return None, schwach
    if RS.search(kopf) and not re.search(r"(?<![r])\bs\s?[45]\b", re.sub(r"\brs\s?[45]\b", "", kopf, flags=re.I), re.I):
        return None, "RS-Modell – nicht gesucht"
    if ALT.search(kopf):
        return None, "ältere Generation (B5–B7)"
    if hubraum_l is not None and not (2.9 <= hubraum_l <= 3.1 or (name == "S5" and 4.1 <= hubraum_l <= 4.3)):
        return None, f"Hubraum {hubraum_l} l passt nicht"
    if generation == "b9" and re.search(r"kompressor|supercharg|\bv8\b|4[.,]2\s?(?:l\s?)?(?:fsi|v8)", f"{kopf} {(text or '')[:2500]}", re.I) \
            and not re.search(r"\bb9\b|\bf5\b|\b8w\b", kopf, re.I):
        return None, "Kompressor/V8 = B8 (B9 hat Turbo)"
    if generation == "b9":
        benziner = re.search(r"t?fsi|\b354\s?(?:ps|hp|cv|k|pk|hk)\b|\b260\s?kw\b|benzin|petrol|gasoline", kopf, re.I)
        if DIESEL.search(kopf) or (not benziner and DIESEL.search((text or "")[:3000])) or (ps is not None and 335 <= ps <= 349 and not V8.search(kopf) and not re.search(r"t?fsi", kopf, re.I)):
            return None, "Diesel (TDI) – nicht gesucht"
    jahr, quelle = _jahr(modelljahr, vin, erstzulassung)
    alles = f"{kopf} {(text or '')[:2500]}"
    if not jahr:
        jahr = _jahr_aus_text(text)
        quelle = "Jahr in der Beschreibung"
    # B8-Merkmale: Kompressor (B9 hat Turbo), 4.2 V8 (nur S5 B8), 333 PS / 245 kW
    b8_technik = re.search(r"kompressor|supercharg|\bv8\b|4[.,]2\s?(?:l|fsi|v8)?\b|\b333\s?(?:ps|hp|cv|k|pk|hk)\b|\b245\s?kw|\bcaua\b|\bcake\b|\bccbb\b|\bcgxc\b", alles, re.I)
    # nur Serien-Leistung zählt als Hinweis – getunte Autos (über 360 PS) sagen nichts über die Generation
    ist_b9 = (bool(B9.search(kopf)) and not (b8_technik and re.search(r"\b260\s?kw", kopf, re.I) and not re.search(r"\bb9\b|\bf5\b|\b8w\b", kopf, re.I))) \
        or (ps is not None and 345 <= ps <= 360 and not b8_technik)
    ist_b8 = bool(B8.search(kopf)) or (ps is not None and 325 <= ps <= 340) or bool(b8_technik)
    if not jahr:
        if generation == "b9" and ist_b9:
            return VERMUTLICH, f"{name} B9 laut Text, aber kein Baujahr"
        if generation == "b8" and ist_b8:
            return VERMUTLICH, f"{name} B8 laut Text, aber kein Baujahr"
        return None, "kein Baujahr"
    if generation == "b8":
        von, bis = (2009, 2016) if name == "S4" else (2007, 2016)
        if jahr < von or jahr > bis + (1 if not ist_b9 else 0):
            return None, f"{quelle} {jahr} – kein {name} B8"
        if jahr >= 2016 and (ist_b9 or not ist_b8):
            return (None, f"{quelle} {jahr}: eher B9") if ist_b9 else (VERMUTLICH, f"{quelle} {jahr}: B8 oder schon B9? Bitte prüfen")
        if ist_b9 and B9.search(kopf):
            return None, "B9-Hinweis im Titel"
        return SICHER, f"{name} B8, {quelle} {jahr}"
    # B9
    if jahr < 2016:
        return None, f"{quelle} {jahr} – noch B8"
    if jahr > 2024 or (name == "S5" and re.search(r"avant|limousine", kopf, re.I) and jahr >= 2024):
        return None, f"{quelle} {jahr} – Nachfolger (B10)"
    if ist_b8 and B8.search(kopf):
        return None, "B8-Hinweis im Titel"
    if jahr == 2016 and not ist_b9:
        return VERMUTLICH, f"{quelle} 2016: B8 oder schon B9? Bitte prüfen"
    return SICHER, f"{name} B9, {quelle} {jahr}"


def _macher(modell_re, generation):
    def einstufen(titel="", text="", modell="", vin="", modelljahr=None, erstzulassung=None, hubraum_l=None, ps=None):
        return _einstufen(modell_re, generation, titel, text, modell, vin, modelljahr, erstzulassung, hubraum_l, ps)
    return einstufen


einstufen_s4b8 = _macher(S4, "b8")
einstufen_s4b9 = _macher(S4, "b9")
einstufen_s5_8t = _macher(S5, "b8")
einstufen_s5b9 = _macher(S5, "b9")


# ---------------------------------------------------------------- s4b5: S4 B5 2.7 V6 Biturbo (1997–2002)
B5 = re.compile(r"\bb5\b|\b8d\b|2[.,]7\s?(?:l\s?)?(?:t\b|v6|biturbo|bi-?turbo|twin)|\bbiturbo\b|bi-?turbo|twin[- ]?turbo|\b26[05]\s?(?:ps|hp|cv|k|pk|hk)\b|\b195\s?kw", re.I)
# Umbauten: Motortausch, A4 auf S4 umgebaut, RS4-Umbau, Swap …
UMBAU_B5 = re.compile(r"umbau|umgebaut|swap|conversion|converted|replica|nachbau|\bclone\b|a4\b.{0,30}\bauf\s?s4|"
                      r"motor\s?(?:tausch|wechsel)|engine swap|przeróbk\w*|přestavb\w*|ombyggd", re.I)


def einstufen_s4b5(titel="", text="", modell="", vin="", modelljahr=None, erstzulassung=None, hubraum_l=None, ps=None):
    kopf = f"{modell} {titel}"
    if not S4.search(kopf):
        return None, "kein S4 im Titel"
    if FREMD.search(kopf):
        return None, "andere Marke / Ankauf"
    if not re.search(r"audi", f"{kopf} {(text or '')[:500]}", re.I):
        return None, "kein Audi erkennbar"
    if TEILE.search(titel or ""):
        return None, "Teile-Anzeige"
    if OPTIK.search(kopf) or UMBAU_B5.search(kopf):
        return None, "Umbau / A4 mit S4-Optik – nicht gesucht"
    if KLEINMOTOR.search(kopf) or re.search(r"(?<![a-z0-9])a\s?4\b", kopf, re.I):
        return None, "A4 – kein echter S4"
    if RS.search(kopf):
        return None, "RS4 – nicht gesucht"
    if re.search(r"\bb[6-9]\b|\b8e\b|\b8h\b|\b4[.,]2\b|\bv8\b|t?fsi|tdi|diesel", kopf, re.I):
        return None, "andere Generation (B6–B9 / V8 / TFSI / Diesel)"
    if hubraum_l is not None and not 2.6 <= hubraum_l <= 2.8:
        return None, f"Hubraum {hubraum_l} l – kein 2.7 Biturbo"
    if ps is not None and not 240 <= ps <= 300 and ps < 400:
        return None, f"{ps} PS – kein S4 B5 (265 PS)"
    alles = f"{kopf} {(text or '')[:3000]}"
    umbau_text = UMBAU_B5.search((text or "")[:3000])
    if umbau_text and re.search(r"a4|motor|engine|swap", umbau_text.string[max(0, umbau_text.start() - 60):umbau_text.end() + 60], re.I):
        return None, "Umbau laut Beschreibung – nicht gesucht"
    jahr, quelle = _jahr(modelljahr, vin, erstzulassung)
    if not jahr:
        if B5.search(kopf):
            return VERMUTLICH, "S4 B5 laut Titel, aber kein Baujahr"
        return None, "kein Baujahr"
    if jahr < 1997 or jahr > 2003:
        return None, f"{quelle} {jahr} – kein S4 B5"
    if jahr == 2003 and not B5.search(alles):
        return VERMUTLICH, f"{quelle} 2003: B5 oder schon B6 (V8)? Bitte prüfen"
    return SICHER, f"S4 B5, {quelle} {jahr}"
