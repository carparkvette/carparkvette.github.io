"""Prüft, ob ein Inserat ein gesuchter BMW 5er ist:

  bmw5f – 535i (Benziner) der F-Reihe (F10 Limousine, F11 Touring), NUR Facelift (LCI, ab 07/2013 bis 2017)
  bmw5g – 540i der G-Reihe (G30 Limousine, G31 Touring), 2017–2023

NICHT gesucht: Vor-Facelift F10/F11 (2010–06/2013), 5er Gran Turismo (F07/G32), E60/E61, E39 540i,
der neue G60/G61 (ab 10/2023), alle Diesel (535d, 540d …), M550i / 530d usw.

Die erste zutreffende Regel entscheidet:
  1. Modellbezeichnung (535i/535d bzw. 540i) muss in Titel/Modell stehen
  2. Ausschlüsse: Gran Turismo, falsche Baureihe (E60, G60 …), „Vor-Facelift“
  3. Baujahr bzw. Erstzulassung im passenden Zeitraum (Facelift-Hinweis bei EZ 2013 nötig)
"""
import re

SICHER = "sicher"
VERMUTLICH = "vermutlich"

M535 = re.compile(r"\b535\s?(?:[id]|xi|xd|ia)\b|\b535(?:i|d)?\s?x[- ]?drive|\bm?535\s?(?:i|d)\b", re.I)
M540 = re.compile(r"\b540\s?ia?\b|\b540i?\s?x[- ]?drive", re.I)
GT = re.compile(r"\bgt\b|gran\s?turismo|active\s?hybrid|\bf07\b|\bg32\b|\b5er\s?gt\b", re.I)
LCI = re.compile(r"\blci\b|facelift|face\s?lift|modellpflege|\bfl\b|\bmopf\b|restyl|lift(?:ing)?\b", re.I)
VOR_LCI = re.compile(r"vor[- ]?facelift|pre[- ]?lci|pre[- ]?facelift|\bvfl\b|przed\s?lift|\bpre[- ]?lift", re.I)
E_REIHE = re.compile(r"\be(?:39|60|61)\b", re.I)
G_REIHE = re.compile(r"\bg3[01]\b", re.I)
F_REIHE = re.compile(r"\bf1[01]\b", re.I)
G60 = re.compile(r"\bg6[01]\b", re.I)


def jahr_aus_vin(vin: str) -> int | None:
    return None   # europäische BMW-VINs enthalten das Baujahr nicht zuverlässig


def modell_aus_text(text: str) -> str:
    """'535d xDrive' / '540i' … für die Anzeige."""
    t = text or ""
    m = M540.search(t)
    if m:
        name = "540i"
    else:
        m = M535.search(t)
        if not m:
            return ""
        g = m.group(0)
        if re.search(r"535\s?(?:d|xd)\b|535d", g, re.I):
            name = "535d"
        elif re.search(r"535\s?(?:i|xi)\b|535i", g, re.I):
            name = "535i"
        elif re.search(r"535\s?d\b|\bdiesel\b|\bnafta\b|\bdízel\b|\b31[0-3]\s?(?:ps|hp|cv|k)\b|\b230\s?kw", t, re.I):
            name = "535d"
        elif re.search(r"535\s?i\b|\bbenzin|\bpetrol\b|\bbenzyna|\b306\s?(?:ps|hp|cv|k)\b|\b225\s?kw", t, re.I):
            name = "535i"
        else:
            name = "535"
    if re.search(r"x[- ]?drive", t, re.I):
        name += " xDrive"
    return name


def bmw_variante(text: str) -> str:
    t = (text or "").lower()
    touring = re.search(r"touring|kombi|combi|\bf11\b|\bg31\b|estate|wagon|universal|\bbreak\b|\bsw\b|stationwagon|"
                        r"stationcar|kombinovan|karavan|kombik|wagen\b", t)
    name = diesel_modell(text) or modell_aus_text(text) or "5er"
    return f"{name} {'Touring' if touring else 'Limousine'}"


def _jahr_im_text(alles: str) -> int | None:
    m = re.search(r"(?:\b(?:mj|my|modelljahr|model\s*year|baujahr|bj\.?|ez|rok|r\.v\.|year)\s*:?\s*)(20\d\d)\b", alles) \
        or re.search(r"\b(20\d\d)\s+bmw\b", alles)
    return int(m.group(1)) if m else None


def _einstufen(art: str, titel, text, modell, modelljahr, erstzulassung, ps):
    kopf = f"{modell} {titel}"
    alles = f"{kopf} {(text or '')[:3000]}"
    muster = M535 if art == "f" else M540
    lose = re.search(r"\bbmw\b.*\b" + ("535" if art == "f" else "540") + r"\b(?![.,]\d)", kopf, re.I)
    if not muster.search(kopf) and lose:
        # nur "BMW 535" ohne i/d: Kraftstoff aus dem Text entscheidet
        if re.search(r"diesel|dyzel|nafta|\btdi\b|gasóleo|gasolio|dízel|дизел", alles, re.I):
            return None, "Diesel laut Inserat – nicht gesucht"
        if not re.search(r"benzin|petrol|gasolin|benzyna|essence", alles, re.I):
            return None, "BMW 535/540 ohne Angabe Benzin/Diesel"
        kopf = re.sub(r"\b(535|540)\b", r"\1i", kopf, count=1)
    if not muster.search(kopf):
        return None, f"kein {'535i' if art == 'f' else '540i'} im Titel"
    if re.search(r"\b(?:1[23]5|3[34]5|4[34]5|6[34]0|7[34]0)\s?[id]\b|\bx[3-6]\b|\bn5[57][bd]30\b|двигател|silnik\b|\bengine\b|\bmotor\s+(?:n5|komplett|defekt)", kopf, re.I):
        return None, "nennt andere Modelle / Motor – vermutlich ein Teil"
    if GT.search(kopf):
        return None, "5er Gran Turismo – nicht gesucht"
    if E_REIHE.search(kopf):
        return None, "ältere Baureihe (E39/E60/E61)"
    if art == "f" and modell_aus_text(alles[:800]).startswith("535d"):
        return None, "535d – Diesel, nicht gesucht"
    if re.search(r"\b(?:535|540)\s?(?:d|xd)\b|\b(?:535|540)d", kopf, re.I):
        return None, "Diesel – nicht gesucht"
    if art == "f":
        if G_REIHE.search(kopf) or G60.search(kopf):
            return None, "G-Reihe – 535 gibt es dort nicht"
        if VOR_LCI.search(kopf):
            return None, "Vor-Facelift – nicht gesucht"
        if ps and 295 <= ps <= 300:
            return None, f"{ps} PS = 535d vor dem Facelift"
        von, bis = 2013, 2017
    else:
        if F_REIHE.search(kopf) or G60.search(kopf):
            return None, "falsche Baureihe (F10 / G60)"
        if ps and ps >= 370:
            return None, f"{ps} PS – neuer G60 540i"
        von, bis = 2017, 2023
    if art == "f" and modelljahr == 2013:
        return None, "US-Modelljahr 2013 = Vor-Facelift (Facelift ab Modelljahr 2014)"
    jahr = modelljahr or erstzulassung or _jahr_im_text(alles.lower())
    quelle = "Modelljahr" if modelljahr else "Erstzulassung" if erstzulassung else "Jahr im Text"
    if not jahr:
        if art == "f" and LCI.search(alles) and F_REIHE.search(alles):
            return VERMUTLICH, "F10/F11 Facelift laut Text, aber kein Baujahr"
        return None, "kein Baujahr / keine Erstzulassung"
    if jahr < von or jahr > bis:
        return None, f"{quelle} {jahr} – außerhalb {von}–{bis}"
    if art == "f" and jahr == 2013:
        if VOR_LCI.search(alles):
            return None, "EZ 2013, aber Vor-Facelift laut Text"
        if LCI.search(alles) or (ps and ps >= 310 and "535d" in modell_aus_text(kopf)):
            return SICHER, "EZ 2013 und Facelift (LCI) laut Inserat"
        return VERMUTLICH, "EZ 2013 – Facelift erst ab 07/2013, bitte prüfen"
    if art == "f" and VOR_LCI.search(alles[:1500]):
        return None, "Vor-Facelift laut Text"
    return SICHER, f"{modell_aus_text(kopf)}, {quelle} {jahr}"


def einstufen_f(titel="", text="", modell="", vin="", modelljahr=None, erstzulassung=None, hubraum_l=None, ps=None):
    return _einstufen("f", titel, text, modell, modelljahr, erstzulassung, ps)


def einstufen_g(titel="", text="", modell="", vin="", modelljahr=None, erstzulassung=None, hubraum_l=None, ps=None):
    return _einstufen("g", titel, text, modell, modelljahr, erstzulassung, ps)


# ---------------------------------------------------------------- bmw5d: F10/F11 Diesel 530d / 535d / M550d
# F10 Limousine / F11 Touring, 2010–2017 (Vor-Facelift und Facelift). 530d 245/258 PS, 535d 299/313 PS, M550d 381 PS.
# NICHT: 520d/525d, 530d/540d der G-Reihe (ab 2017), E60/E61, Gran Turismo (F07), alle Benziner.
M_DIESEL = re.compile(r"\bm?5(?:30|35|50)\s?(?:d|xd)\b|\bm?5(?:30|35|50)d\s?x[- ]?drive|\bm550\s?d\b|\bm550d", re.I)


def diesel_modell(text: str) -> str:
    m = M_DIESEL.search(text or "")
    if not m:
        return ""
    zahl = re.search(r"5(30|35|50)", m.group(0)).group(0)
    name = "M550d" if zahl == "550" else f"{zahl}d"
    return name + (" xDrive" if re.search(r"x[- ]?drive", text or "", re.I) else "")


def einstufen_d(titel="", text="", modell="", vin="", modelljahr=None, erstzulassung=None, hubraum_l=None, ps=None):
    kopf = f"{modell} {titel}"
    alles = f"{kopf} {(text or '')[:3000]}"
    if not M_DIESEL.search(kopf):
        lose = re.search(r"\bbmw\b.*\b5(?:30|35|50)\b(?![.,]\d)", kopf, re.I)
        if not (lose and re.search(r"diesel|dyzel|nafta|gasóleo|gasolio|dízel|дизел", alles, re.I)):
            return None, "kein 530d/535d/M550d im Titel"
        kopf = re.sub(r"\b(5(?:30|35|50))\b", r"\1d", kopf, count=1)
    if re.search(r"\b(?:1[12]8|3[23]0|4[23]0|6[34]0|7[34]0)\s?[id]\b|\bx[3-7]\b|\bn57\w*\b|двигател|silnik\b|\bengine\b|\bmotor\s+(?:n57|komplett|defekt)", kopf, re.I):
        return None, "nennt andere Modelle / Motor – vermutlich ein Teil"
    if GT.search(kopf):
        return None, "5er Gran Turismo – nicht gesucht"
    if E_REIHE.search(kopf):
        return None, "ältere Baureihe (E60/E61)"
    if G_REIHE.search(kopf) or G60.search(kopf):
        return None, "G-Reihe – nicht gesucht (nur F10/F11)"
    if re.search(r"\b5(?:30|35|40|50)\s?(?:i|xi)\b|benzin(?!er)|petrol", kopf, re.I) and not M_DIESEL.search(kopf):
        return None, "Benziner – nicht in diesem Reiter"
    if hubraum_l is not None and not 2.9 <= hubraum_l <= 3.1:
        return None, f"Hubraum {hubraum_l} l – kein 3.0 Diesel"
    if ps is not None and ps < 235:
        return None, f"nur {ps} PS – kein 530d/535d/M550d"
    jahr = modelljahr or erstzulassung or _jahr_im_text(alles.lower())
    quelle = "Modelljahr" if modelljahr else "Erstzulassung" if erstzulassung else "Jahr im Text"
    if not jahr:
        if F_REIHE.search(alles):
            return VERMUTLICH, f"{diesel_modell(kopf)} F10/F11 laut Text, aber kein Baujahr"
        return None, "kein Baujahr / keine Erstzulassung"
    if jahr < 2010 or jahr > 2017:
        return None, f"{quelle} {jahr} – außerhalb 2010–2017 (F10/F11)"
    if jahr == 2017 and not F_REIHE.search(alles) and not LCI.search(alles):
        return VERMUTLICH, f"{quelle} 2017: F10 oder schon G30? Bitte prüfen"
    return SICHER, f"{diesel_modell(kopf)}, {quelle} {jahr}"
