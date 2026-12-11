"""Passt das Teil auf einen Audi S4 B8 / B8.5 (3.0 TFSI Kompressor)?

Ergebnis: dict mit
  passt:   "s4"     = Shop nennt ausdrücklich S4 B8/B8.5
           "motor"  = Teil für den 3.0-TFSI-Kompressormotor (S4/S5 B8, SQ5, A6/A7 C7 …) – passt meist
  vfl, fl: True/False – passt auf Vorfacelift (2009–2012) / Facelift B8.5 (2013–2016)
  karosse: "" (egal) | "avant" | "limo" | "cabrio/coupe"
  grund:   kurzer Text, warum
oder None, wenn es nicht passt.
"""
import re

S4_B8 = [
    r"\bb8(?:\.5)?\s*[-/ ]?\s*s4\b", r"\bs4\b[^.\n|]{0,40}\bb8(?:\.5)?\b", r"\bb8(?:\.5)?\b[^.\n|]{0,40}\bs4\b",
    r"\bs4\s*(?:\(|/|-)\s*b8", r"\b8k\b[^.\n]{0,20}\bs4\b",
]
# Jahresangaben wie "2010-2016 Audi S4" oder "Audi S4 2013-2016"
JAHRE_S4 = re.compile(r"(20(?:09|1[0-6]))\s*(?:-|–|to|bis)\s*(20(?:09|1[0-6])|\+)\s*(?:audi\s+)?(?:a4\s*/\s*)?s4\b"
                      r"|\baudi\s+s4\b[^.\n]{0,15}?(20(?:09|1[0-6]))\s*(?:-|–|to|bis)\s*(20(?:09|1[0-6]))", re.I)
MOTOR = re.compile(r"\b3\.0\s?(?:t\b|tfsi|l?\s*(?:v6\s*)?supercharg)|\bcgxc\b|\bccba\b|\bcaka\b|\bcakb\b|\bcrec\b"
                   r"|\b3\.0\s*l?\s*v6\s*(?:tfsi|supercharg)", re.I)
AUDI = re.compile(r"\baudi\b|\b(?:s4|s5|sq5|a6|a7|a8|q5|q7)\b", re.I)
FREMD = re.compile(r"\b(?:bmw|porsche|vw|volkswagen|touareg|cayenne|macan|panamera|mercedes|toyota|supra|nissan|"
                   r"n5[45]|s5[58]|b58|ea839|b9|2\.9t|kia|hyundai|ford|mini)\b", re.I)
B8_ERWAEHNT = re.compile(r"\bb8\b|\bb8\.5\b|20(?:09|1[0-6])\s*[-–]\s*20(?:1[0-6])", re.I)


ANDERER_3L = re.compile(r"\bcrec\b|c7\.5|gen\s*2|\b4m\b|\b8r\b(?!.*\bb8\b)|\bq7\b|\ba8\b|\bc6\b|\bc8\b|\bb10\b|ea839", re.I)
MOTOR_KATEGORIEN = {"Kompressor & Ansaugung", "Motor intern", "Motor-Anbauteile"}


# Titel nennt ausdrücklich ein anderes Auto / einen anderen Motor – dann zählt die Passformliste im Text nicht
ANDERES_AUTO = re.compile(r"\bc7(?:\.5)?\b|\b4g\b|\bd4\b|\b4m\b|\b8r\b|\b8s\b|\b8j\b|\b8v\b|\b8p\b|\btt\s?rs\b|\btts?\b|\brs3\b|\bs3\b|\ba3\b|"
                          r"\b(?:a6|a7|a8|q5|sq5|q7|sq7|r8)\b|\bcrec\b|\bpq35\b|\bpq45\b|\bmqb\b|\bgolf\b(?!\s*ball)|\bgti\b|\bjetta\b|\bsupra\b|\bhuracan\b|"
                          r"\bg8[0-7]\b|\bm[34]\b|\btoyota\b|\bhonda\b|\bsubaru\b", re.I)
EIGENES_AUTO = re.compile(r"\bs4\b|\bb8(?:\.5)?\b|\b8k\b|\b8t\b|\ba4\b|\ba5\b|\bs5\b|\bea837\b", re.I)
KLEINER_MOTOR = re.compile(r"\b(?:1\.8|2\.0|2\.5)\s?(?:t\b|tfsi|tsi|l\b)|\bea888(?:\.\d)?\b|\bea113\b|\btdi\b", re.I)


def pruefen(titel: str, tags: list, typ: str, text: str, motorteil: bool = True) -> dict | None:
    kopf = f"{titel} | {' | '.join(tags or [])} | {typ or ''}"
    alles = f"{kopf} | {text[:6000]}"
    # Titel nennt anderes Auto (A6/A7 C7, Q5, TT RS, Supra …) und nicht S4/A4/A5/B8 -> passt nicht
    if ANDERES_AUTO.search(titel) and not EIGENES_AUTO.search(titel):
        return None
    # Titel nennt nur 2.0T/1.8T/TDI/EA888 (nicht den 3.0 TFSI) -> anderer Motor, oft anderes Fahrwerk
    if KLEINER_MOTOR.search(titel) and not re.search(r"\b3\.0|\bea837\b|\bs4\s*[-/]\s*s5\b", titel, re.I) \
            and not re.search(r"zoll|\br[äa]der\b|\bwheels?\b|felge|teppich|matte|\bmats?\b", titel, re.I):
        return None
    if any(re.search(m, kopf, re.I) for m in S4_B8) or JAHRE_S4.search(kopf):
        passt, grund = "s4", "Shop nennt S4 B8"
    elif any(re.search(m, alles, re.I) for m in S4_B8) or JAHRE_S4.search(alles):
        passt, grund = "s4", "S4 B8 in der Passformliste"
    elif (MOTOR.search(f"{titel} | {typ}") and AUDI.search(alles) and motorteil
          and not FREMD.search(titel) and not ANDERER_3L.search(titel)):
        # nur Teile AM Motor (nicht Lenkrad, Auspuff, Fahrwerk eines Q7/A6 …), die 3.0 TFSI im Titel tragen
        passt, grund = "motor", "Teil für den 3.0-TFSI-Kompressormotor (wie im S4 B8) – Passform im Shop prüfen"
    else:
        return None
    # B9 / neuere S4 ausdrücklich und B8 gar nicht? -> raus
    if re.search(r"\bb9\b|20(?:1[7-9]|2\d)\s*\+?\s*(?:audi\s+)?s4", kopf, re.I) and not B8_ERWAEHNT.search(alles):
        return None
    # Baujahre nur aus dem Titel (Tags/Beschreibung sind bei vielen Shops unvollständig)
    # (Angaben nur in der Beschreibung sind zu unsicher -> dann "passt beide")
    quelle = titel if B8_ERWAEHNT.search(titel) or re.search(r"facelift|b8\.5", titel, re.I) else ""
    vfl, fl = _modelljahre(quelle) if quelle else (True, True)
    return {"passt": passt, "vfl": vfl, "fl": fl, "karosse": _karosse(kopf), "grund": grund}


def _modelljahre(t: str):
    t2 = t.lower().replace("pre-facelift", "vfl").replace("prefacelift", "vfl")
    t2 = re.sub(r"\bb8\s*(?:facelift|fl)\b", "b8.5", t2)
    fl_hinweis = bool(re.search(r"b8\.5|b8/8\.5|facelift|\bfl\b", t2))
    vfl_hinweis = bool(re.search(r"\bb8\b(?!\.5)", t2))          # "B8" allein (auch in "B8/B8.5")
    vfl_nur = bool(re.search(r"\bvfl\b|\[2007-2011\]", t2))      # ausdrücklich Vorfacelift
    for von, bis in re.findall(r"(20(?:0[789]|1\d))\s*(?:-|–|to|bis)\s*(20(?:0\d|1\d)|\+)", t2):
        v = int(von); b = 2016 if bis == "+" else int(bis)
        if v <= 2012 and b >= 2009:
            vfl_hinweis = True
            if b <= 2012:
                vfl_nur = True
        if b >= 2013 and v <= 2016:
            fl_hinweis = True
    if fl_hinweis and not vfl_hinweis:
        return False, True      # nur Facelift (z. B. "B8.5 S4", "2013-2016")
    if vfl_nur and not fl_hinweis:
        return True, False      # nur Vorfacelift (z. B. "2010-2012", "pre-facelift")
    return True, True           # beide – auch bei "B8" ohne Jahre (US-Shops meinen meist B8 + B8.5)


def _karosse(t: str) -> str:
    t = t.lower()
    avant = bool(re.search(r"\bavant\b|\bwagon\b|\bestate\b|\bkombi\b", t))
    limo = bool(re.search(r"\bsedan\b|\blimousine\b|\bsaloon\b", t))
    if avant and not limo:
        return "avant"
    if limo and not avant:
        return "limo"
    return ""
