"""Ausstattung der Corvette C7 Z06 erkennen – für die Filter und die "Ausstattungs-Punkte".

Quellen (zusammen durchsucht): Titel, Inseratstext, Ausstattungsliste der Seite und die
Paketangabe aus der Fahrgestellnummer (US-Behörde NHTSA, z. B. "Z06 Premium 3LZ").

Wissenswertes zur C7 Z06:
- Pakete: 1LZ (Basis), 2LZ (+ HUD, Navi, Bose, Sitzheizung/-lüftung, Memory),
          3LZ (+ Napa-Leder, Wildleder-Mikrofaser, mehr Leder/Carbon innen) – Ausstattung "voll"
- Z07-Paket: Carbon-Keramik-Bremsen, Michelin Pilot Sport Cup 2, Carbon-Aero (Splitter,
  Seitenschweller, großer Heckflügel), straffere Abstimmung
- Einzeln: Carbon-Keramik-Bremsen (J57), Competition-Sportsitze (AQ9), Carbon-Aero (CFZ/CFV),
  Carbon-Dach, Front-Lift (E60), Performance Data Recorder (UQT)
"""
import re

MERKMALE = [
    # (Schlüssel, Anzeige-Name, Muster, Punkte)
    ("z07", "Z07-Paket", r"\bz-?07\b|ultimate performance package", 3),
    ("kb", "Carbon-Keramik-Bremsen", r"carbon[- ]?(?:ceramic|keramik)|keramik[- ]?(?:brems|bremse|scheiben)|ceramic brake|"
                                     r"\bccb\b|\bj57\b|keramick\w* brzd|ceramiczn\w* hamul|keramiske bremser|keramiska bromsar|"
                                     r"keramische remmen|carbon[- ]?keramische", 2),
    ("cs", "Competition-Sitze", r"competition(?:[- ]sport)?[- ]?(?:bucket )?seats?|comp(?:etition)? seats?|\baq9\b|"
                                r"competition[- ]?(?:sitze|sportsitze|stoelen|säten|seter|sedadla|fotele)|sportschalensitze|"
                                r"schalensitze", 2),
    ("ca", "Carbon-Aero-Paket", r"carbon(?:[- ]?fib(?:er|re))?[- ]?aero|\bcf[vz]\b|stage ?3 aero|aero[- ]?(?:paket|package|kit) .{0,20}carbon|"
                                r"carbon[- ]?(?:splitter|spoiler|heckflügel|wing|side ?skirts?|schweller)", 1),
    ("cd", "Carbon-Dach", r"carbon[- ]?(?:fib(?:er|re) )?(?:roof|dach|tak|dak|střech|dach)|visible carbon (?:fib(?:er|re) )?roof|\bcfx\b", 1),
    ("li", "Front-Lift", r"front[- ]?(?:end )?lift|lift[- ]?(?:system|funktion|achse|function)|frontlift|\be60\b|"
                         r"nose ?lift|liftsysteem|podnoszenie przodu|zvedání přední", 1),
    ("pdr", "Performance Data Recorder", r"performance data recorder|\bpdr\b|\buqt\b|datenrekorder|data recorder", 1),
    ("hud", "Head-up-Display", r"\bhud\b|head[- ]?up", 0),
    ("nav", "Navigation", r"\bnavi\w*|\bgps\b", 0),
    ("bel", "Sitzbelüftung", r"ventilated|cooled seats|belüftet\w*|sitzbelüftung|stoelventilatie|wentylowan\w*|ventilovan\w*|ventilerade|ventilerte", 0),
    ("suede", "Wildleder/Mikrofaser", r"sueded? microfiber|suede|alcantara|mikrofaser|wildleder", 0),
    ("napa", "Napa-Leder", r"napp?a", 0),
    ("ed", "Sondermodell", r"c7\.?r edition|carbon 65|drivers? series|le mans edition|jake edition|80th|"
                           r"heritage package|competition gray edition", 1),
]
_MUSTER = [(k, n, re.compile(m, re.I), p) for k, n, m, p in MERKMALE]
_PAKET = re.compile(r"(?<![\w-])([123])\s?-?lz\b", re.I)
_MANUELL = re.compile(r"7[- ]?(?:speed|gang|gear|stup\w*|biegow\w*|vxl|växlad|trins?)\b(?! ?auto)|\bmanual\b|manuell\w*|schaltgetriebe|"
                      r"handgeschakeld|manuál\w*|manualn\w*|\bm7\b|stick ?shift", re.I)
_AUTOMATIK = re.compile(r"8[- ]?(?:speed|gang|gear|stup\w*|biegow\w*|vxl|trins?)|automati\w*|paddle|\ba8\b|automaat|automat\b", re.I)


def erkennen(text: str, vin_trim: str = "", getriebe: str = "") -> dict:
    """Ergebnis z. B. {"pk": "3LZ", "pq": "VIN", "z07": True, "kb": True, …, "pt": 9, "liste": [...]}"""
    erg: dict = {}
    # Paket: VIN ist sicher, sonst die Angabe im Inserat
    m = re.search(r"([123])LZ", vin_trim or "")
    if m:
        erg["pk"], erg["pq"] = f"{m.group(1)}LZ", "VIN"
    else:
        pakete = {f"{x}LZ" for x in _PAKET.findall(text or "")}
        if len(pakete) == 1:
            erg["pk"], erg["pq"] = pakete.pop(), "Inserat"
        elif pakete:  # mehrere genannt (z. B. "2LZ/3LZ"-Vergleich) – das höchste nehmen, aber unsicher
            erg["pk"], erg["pq"] = max(pakete), "Inserat (unklar)"
    liste = []
    punkte = {"3LZ": 3, "2LZ": 1}.get(erg.get("pk"), 0)
    for k, name, muster, p in _MUSTER:
        if muster.search(text or ""):
            erg[k] = True
            liste.append(name)
            punkte += p
    if erg.get("z07"):  # Z07 enthält Keramikbremsen und Carbon-Aero
        for k, name, p in (("kb", "Carbon-Keramik-Bremsen", 2), ("ca", "Carbon-Aero-Paket", 1)):
            if not erg.get(k):
                erg[k] = True
                liste.append(name + " (im Z07 enthalten)")
                punkte += p
    if not erg.get("pk") and erg.get("hud") and erg.get("nav"):
        erg["pk"], erg["pq"] = "2LZ+", "vermutet (HUD + Navi)"
    g = (getriebe or "").lower()
    if "schalt" in g or "manu" in g or (not g and _MANUELL.search(text or "") and not _AUTOMATIK.search(text or "")):
        erg["gt"] = "Schalter (7-Gang)"
    elif "auto" in g or _AUTOMATIK.search(text or ""):
        erg["gt"] = "Automatik (8-Gang)"
    erg["pt"] = punkte
    erg["liste"] = liste
    return erg
