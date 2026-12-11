"""Passt das Teil auf eine Corvette C5 (1997–2004), C6 (2005–2013) oder C7 Z06 (2015–2019)?

Ergebnis: dict mit
  fz:     Liste der passenden Fahrzeuge, z. B. ["c5", "c6"]
  genau:  True = Generation (C5/C6/C7/Z06) oder Baujahre ausdrücklich genannt,
          False = nur über den Motor (LS1/LS2/LT4 …) erkannt
  grund:  kurzer Text, warum
oder None, wenn es auf keine der drei passt.
"""
import re

CORVETTE = re.compile(r"corvette|\bvette\b", re.I)
GEN = {
    "c5": re.compile(r"(?<![a-z0-9])c5(?![0-9])(?!\s*/?\s*(?:a6|rs6|s6|allroad))", re.I),
    "c6": re.compile(r"(?<![a-z0-9])c6(?![0-9])(?!\s*/?\s*(?:a6|rs6|s6|a8|allroad))", re.I),
    "c7": re.compile(r"(?<![a-z0-9])c7(?![0-9.])", re.I),
}
Z06 = re.compile(r"\bz0?6\b|\bz-06\b", re.I)
NUR_STINGRAY = re.compile(r"\bstingray\b(?![^|]{0,30}\bz06)|\bnon[- ]?z06\b|\bexcept z06\b|\bbase model\b", re.I)
# Motoren: LS1/LS6 = C5, LS2/LS3/LS7/LS9 = C6, LT4 = C7 Z06 (LT1 = C7 Stingray, nicht gesucht)
MOTOR = {"c5": re.compile(r"\bls[16]\b", re.I), "c6": re.compile(r"\bls[2379]\b", re.I), "c7z06": re.compile(r"\blt4\b", re.I)}
JAHRE = {"c5": (1997, 2004), "c6": (2005, 2013), "c7z06": (2015, 2019)}
JAHR_BEREICH = re.compile(r"(?<![\d.])((?:19|20)?\d\d)\s*(?:-|–|to|thru|bis)\s*((?:19|20)?\d\d|\+|up|present)(?![\d.])", re.I)
JAHR_EINZELN = re.compile(r"(?<![\d.])(199[7-9]|20[01]\d)(?![\d.])")
# Andere Autos/Generationen, die sonst durchrutschen würden
FREMD_TITEL = re.compile(r"\b(?:camaro|firebird|trans am|gto|cts-?v|g8|silverado|sierra|tahoe|chevelle|nova|c10|"
                         r"mustang|charger|challenger|audi|bmw|porsche)\b", re.I)


def _jahr(s: str) -> int | None:
    s = s.lower()
    if s in ("+", "up", "present"):
        return 2030
    j = int(s)
    if j < 100:
        j += 1900 if j >= 50 else 2000
    return j if 1950 <= j <= 2030 else None


def _aus_jahren(t: str) -> set:
    fz = set()
    for m in JAHR_BEREICH.finditer(t):
        von, bis = m.groups()
        if len(von) == 2 and (not CORVETTE.search(t[max(0, m.start() - 25):m.end() + 25])
                              or re.match(r"\s*(?:mm|cm|in\b|\"|'|lbs?|psi|%|v\b|amp|a\b|x\b|pcs|pc\b|pack)", t[m.end():], re.I)):
            continue   # "10-12mm" ist kein Baujahr
        v, b = _jahr(von), _jahr(bis)
        if not v or not b or b < v or b - v > 40:
            continue
        for f, (a, e) in JAHRE.items():
            if v <= e and b >= a:
                fz.add(f)
    if not fz:
        for j in JAHR_EINZELN.findall(t):
            for f, (a, e) in JAHRE.items():
                if a <= int(j) <= e:
                    fz.add(f)
    return fz


# Fanartikel/Kleidung sind keine Teile
MERCH = re.compile(r"\b(?:t-?shirt|shirt|hoodie|jacket|hat|cap|beanie|leash|collar|money clip|key ?chain|key ?ring|keyfob holder|mug|"
                   r"tumbler|koozie|poster|print|canvas|sign|clock|stool|chair|ornament|die-?cast|1:\d\d|model car|socks|apparel|"
                   r"sweatshirt|polo|blanket|towel|watch|wallet|lanyard|magnet|sticker|flag|banner|book|dvd|calendar|toy|kids)\b", re.I)


def pruefen(titel: str, tags: list, typ: str, text: str) -> dict | None:
    if MERCH.search(titel):
        return None
    kopf = f"{titel} | {' | '.join(tags or [])} | {typ or ''}"
    alles = f"{kopf} | {text[:6000]}"
    titel_vette = CORVETTE.search(titel)
    if not titel_vette and not CORVETTE.search(kopf):
        return None
    if FREMD_TITEL.search(titel) and not titel_vette or re.search(r"\b(?:audi|bmw|porsche)\b", titel, re.I):
        return None
    fz, genau = set(), True
    for g, muster in GEN.items():
        if muster.search(kopf):
            fz.add("c7z06" if g == "c7" else g)
    c7_ohne_z06 = "c7z06" in fz and not Z06.search(kopf)
    if not fz:
        fz = _aus_jahren(titel) or _aus_jahren(kopf)
        c7_ohne_z06 = "c7z06" in fz and not Z06.search(kopf)
    if not fz:
        # nur über den Motor
        fz = {f for f, m in MOTOR.items() if m.search(kopf)}
        genau = False
    if not fz:
        return None
    # C7: Teile ausdrücklich nur für die Stingray (z. B. schmale Karosserie) nicht für die Z06
    if "c7z06" in fz and c7_ohne_z06 and NUR_STINGRAY.search(kopf):
        fz.discard("c7z06")
    # nur C8 / C4 / C3 genannt und keins von unseren? -> schon oben leer
    if not fz:
        return None
    namen = {"c5": "C5", "c6": "C6", "c7z06": "C7 Z06"}
    grund = ("Shop nennt " if genau else "Motor passt (") + " / ".join(namen[f] for f in sorted(fz)) + ("" if genau else ") – Passform im Shop prüfen")
    if "c7z06" in fz and c7_ohne_z06:
        grund += " · für C7 allgemein – bei Karosserieteilen prüfen, ob Z06 (breiter) passt"
    return {"fz": sorted(fz), "genau": genau, "grund": grund}
