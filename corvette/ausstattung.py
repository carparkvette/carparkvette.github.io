"""Erkennt Farbe, Getriebe und Ausstattung aus den Inseratsdaten (für die Filter).

Die Seiten liefern das sehr unterschiedlich (oder gar nicht). Darum wird zuerst das
eigene Feld der Seite genommen, sonst Titel und Beschreibung durchsucht – in vielen
Sprachen. Ergebnis ist immer ein einheitlicher deutscher Begriff.
"""
import re

# Reihenfolge wichtig: spezielle GM-Farbnamen zuerst
FARBEN = [
    ("Rot", r"torch red|magnetic red|dark red|red|rouge|rosso|rojo|vermelho|rot|czerwon\w*|červen\w*|červen|piros|ro[sș]u|röd|rød|rood|punainen|червен\w*"),
    ("Schwarz", r"black|noir|nero|negro|preto|schwarz|czarn\w*|čern\w*|fekete|negru|svart|zwart|musta|черен"),
    ("Weiß", r"speedway white|arctic white|white|blanc|bianco|blanco|branco|wei(?:ß|ss)|biał\w*|bíl\w*|biel\w*|fehér|vit|hvit|hvid|wit|valkoinen|бял"),
    ("Silber", r"sebring silver|quicksilver|silver|argent\w*|plata|prata|silber|srebrn\w*|stříbr\w*|strieborn\w*|ezüst|argintiu|sølv|zilver|hopea|сребрист\w*"),
    ("Grau", r"light pewter|pewter|spiral gr[ae]y|gr[ae]y|gris|grigio|cinza|grau|szar\w*|šed\w*|szürke|grå|grijs|harmaa|сив"),
    ("Blau", r"nassau blue|electron blue|le mans blue|navy|blue|bleu|blu|azul|blau|niebiesk\w*|modr\w*|kék|albastru|blå|blauw|sininen|син"),
    ("Gelb", r"millennium yellow|yellow|jaune|giallo|amarillo|amarelo|gelb|żółt\w*|žlut\w*|sárga|galben|gul|geel|keltainen|жълт"),
    ("Grün", r"bowling green|green|vert|verde|grün|gruen|zielon\w*|zelen\w*|zöld|grön|grøn|groen|vihreä|зелен"),
    ("Orange", r"orange|arancio\w*|naranja|laranja|pomarańcz\w*|oranžov\w*|narancs\w*|portocaliu"),
    ("Lila", r"radar purple|purple|violett?|viola|morado|fiolet\w*|fialov\w*|lila"),
    ("Gold/Beige", r"champagne|gold|beige|bronze|złot\w*|zlat\w*|arany"),
]
_FARB_MUSTER = [(name, re.compile(rf"\b(?:{m})\b", re.I)) for name, m in FARBEN]

# Hinweise, dass eine Farbe die AUSSENfarbe ist (nicht Leder/Innenraum)
_INNEN = re.compile(r"(leather|leder|interior|innen|cuir|pelle|skóra|kůže|bőr|piele|skinn|stoffa|cloth|top\b|verdeck|dach)", re.I)

SCHALTER = re.compile(r"\b(manual|manuell\w*|6[- ]?speed(?!\s*auto)|six[- ]speed|m6\b|stick|schalt\w*|handschalt\w*|"
                      r"manuál\w*|manualn\w*|manuál|kézi|manual[ăa]|manuel\w*|manuale|handgeschakeld|"
                      r"manuaali|ръчна)\b", re.I)
AUTOMATIK = re.compile(r"\b(automatic|automatik|automat\w*|a4\b|4[- ]?speed auto\w*|tiptronic|"
                       r"automatyczn\w*|automata|automată|automatique|automatico|automaat|automaatti|автомат\w*)\b", re.I)

AUSSTATTUNG = [
    ("Z51-Paket", r"\bz-?51\b"),
    ("Head-up-Display", r"\bhud\b|head[- ]?up"),
    ("Kompressor/Turbo", r"supercharg\w*|(?<!klima)kompressor|turbo\w*|procharg\w*|vortech|twin[- ]turbo"),
    ("Commemorative Edition", r"commemorative"),
    ("50th Anniversary", r"50th anniversary|50 ?(?:jahre|years)|50th"),
    ("Pace Car", r"pace car"),
    ("Magnetic Ride (F55)", r"magnetic (?:selective )?ride|\bf55\b"),
    ("Fahrwerk F45 (Selective Ride)", r"selective (?:real time )?damping|\bf45\b"),
    ("Glasdach", r"glass roof|glasdach|transparent (?:roof|top)|dual roof"),
    ("Navigation", r"\bnavi\w*|\bgps\b"),
    ("Sportsitze", r"sports? seats?|sportsitz\w*|sport-sitz\w*|competition seats?|recaro"),
    ("3LT/4LT-Paket", r"\b[34]\s?lt\b|\b[34]lt\s?(?:paket|package|pkg)"),
    ("2LT-Paket", r"\b2\s?lt\b"),
    ("Klappenauspuff (NPP)", r"\bnpp\b|dual[- ]mode exhaust|performance exhaust|klappenauspuff|bi-?mode exhaust"),
    ("Umbau/Tuning", r"\bcam(?:med)?\b|nockenwelle|headers|fächerkrümmer|stroker|ls[237]\s?(?:swap|motor|engine)|"
                     r"wide ?body|tuned|tuning|modified|umbau"),
    ("Originalzustand/Sammler", r"all original|unrestored|original paint|originallack|survivor|one owner|1\. hand|erstbesitz"),
]
AUSSTATTUNG_S197 = [
    # Ford Mustang S197
    ("Recaro-Sitze", r"recaro"),
    ("Brembo / Track-Paket", r"brembo|track pa(?:ck|ckage|ket)|\btrack pack\b"),
    ("Performance Package", r"performance pa(?:ck|ckage|ket)"),
    ("Shaker-Soundsystem", r"shaker"),
    ("Xenon/HID", r"\bhid\b|xenon"),
    ("Leder (Premium)", r"\bpremium\b|leather|leder|ledersitze"),
    ("Laguna Seca", r"laguna seca"),
    ("Sperrdifferenzial / 3.73", r"3[.,]73|torsen|limited slip|sperrdiff\w*"),
]
AUSSTATTUNG_BMW = [
    # BMW 535i F10/F11 LCI und 540i G30/G31
    ("M Sportpaket", r"m[- ]?sport(?:paket|packet|pakiet|pack|package|line)?\b|\bm[- ]?paket|\bm[- ]?pack\b|\bm[- ]?pakiet|\bmsport"),
    ("M Performance", r"m[- ]?performance"),
    ("xDrive (Allrad)", r"x[- ]?drive"),
    ("Head-up-Display", r"head[- ]?up|\bhud\b"),
    ("Harman Kardon", r"harman|\bh\s?/?\s?&?\s?k\b"),
    ("Bowers & Wilkins", r"bowers|\bb\s?&\s?w\b"),
    ("Standheizung", r"standheiz|webasto|parking heater|standvärme|värmare|ogrzewanie postojowe|nezávislé topení"),
    ("Panoramadach / Schiebedach", r"panorama|schiebedach|glasdach|sunroof|moonroof|\bgsd\b|\bshd\b|soltak|szyberdach|taklucka"),
    ("Soft-Close", r"soft[- ]?close"),
    ("Komfortsitze", r"komfortsitz|comfort seats?|komfortstolar|fotele komfort"),
    ("Sitzbelüftung", r"belüft|ventilated seats|ventilace|wentylacja"),
    ("Integral-Aktivlenkung", r"aktivlenkung|integral active steering|integral[- ]?aktiv"),
    ("Adaptives Fahrwerk", r"adaptive drive|\bedc\b|adaptiv(?:es)? fahrwerk|dynamic damper|dynamische dämpfer"),
    ("Laserlicht / Adaptive LED", r"laser\s?licht|laserlight|adaptive[n]? led|led[- ]?scheinwerfer|adaptive led"),
    ("Driving Assistant Plus / ACC", r"driving assistant|\bacc\b|abstandstempomat|active cruise|aktiver geschwindigkeitsregler|adaptiv(?:er)? tempomat"),
    ("Nachtsicht", r"night ?vision|nachtsicht"),
    ("Anhängerkupplung", r"anhängerkupplung|\bahk\b|towbar|tow hitch|\bdrag\b|hak holowniczy|tažné"),
    ("Scheckheft / Service lückenlos", r"scheckheft|lückenlos|full service history|serwisowan|servisní knížka|servicebok"),
    ("Unfallfrei", r"unfallfrei|accident[- ]free|bezwypadkow|nehavarovan|olycksfri"),
]
AUSSTATTUNG_AUDI = [
    # Audi S4 / S5 / S6
    ("Sportdifferenzial", r"sport\s?differen|sport diff|sportdiff"),
    ("S-Sportsitze / Schalensitze", r"schalensitz|super ?sport ?sitz|s[- ]sportsitz|sport ?seats? plus|recaro|bucket seats?"),
    ("Bang & Olufsen", r"bang\s?(?:&|und|and)?\s?olufsen|\bb\s?&\s?o\b"),
    ("Matrix-LED", r"matrix"),
    ("Virtual Cockpit", r"virtual cockpit|virtuelles cockpit"),
    ("Head-up-Display", r"head[- ]?up|\bhud\b"),
    ("Luftfahrwerk / adaptiv", r"luftfahrwerk|luftfederung|air suspension|adaptive air|dynamic ride control|\bdrc\b|adaptive dämpfer|magnetic ride|s[- ]?sportfahrwerk plus"),
    ("Keramikbremse", r"keramik|ceramic|carbon[- ]?ceramic"),
    ("Dynamiklenkung", r"dynamiklenkung|dynamic steering"),
    ("Panoramadach / Schiebedach", r"panorama|schiebedach|glasdach|sunroof|moonroof|szyberdach"),
    ("Standheizung", r"standheiz|webasto|parking heater|standvärme|värmare"),
    ("Abstandstempomat (ACC)", r"\bacc\b|abstandstempomat|adaptive cruise|abstandsregel"),
    ("Nachtsicht", r"night ?vision|nachtsicht"),
    ("Carbon-Paket", r"carbon"),
    ("Black Edition / Competition", r"black edition|competition|exclusive|\bplus\b"),
    ("Anhängerkupplung", r"anhängerkupplung|\bahk\b|towbar|hak holowniczy|tažné|\bdrag\b"),
    ("Scheckheft / Service lückenlos", r"scheckheft|lückenlos|full service history|serwisowan|servisní knížka|servicebok"),
    ("Unfallfrei", r"unfallfrei|accident[- ]free|bezwypadkow|nehavarovan|olycksfri"),
]
# Für den Mustang nur diese Corvette-Begriffe mitprüfen (Z51, HUD … gibt es dort nicht)
GEMEINSAM = {"Kompressor/Turbo", "Glasdach", "Navigation", "Klappenauspuff (NPP)", "Umbau/Tuning", "Originalzustand/Sammler"}
_AUSST_MUSTER = [(name, re.compile(m, re.I)) for name, m in AUSSTATTUNG]
_AUDI_MUSTER = [(name, re.compile(m, re.I)) for name, m in AUSSTATTUNG_AUDI] + [x for x in _AUSST_MUSTER if x[0] == "Umbau/Tuning"]
_BMW_MUSTER = [(name, re.compile(m, re.I)) for name, m in AUSSTATTUNG_BMW] + [x for x in _AUSST_MUSTER if x[0] == "Umbau/Tuning"]
_S197_MUSTER = [(name, re.compile(m, re.I)) for name, m in AUSSTATTUNG_S197] + [x for x in _AUSST_MUSTER if x[0] in GEMEINSAM]


def farbe(feld: str, titel: str, beschreibung: str) -> str:
    """Einheitliche Außenfarbe oder ''."""
    for text in (feld or "", titel or ""):
        for name, muster in _FARB_MUSTER:
            if muster.search(text):
                return name
    # In der Beschreibung nur Farben, die nicht beim Leder/Innenraum stehen
    for satz in re.split(r"[.\n;|•!]", (beschreibung or "")[:3000]):
        for name, muster in _FARB_MUSTER:
            treffer = muster.search(satz)
            if treffer:
                umfeld = satz[max(0, treffer.start() - 25): treffer.end() + 25]
                if not _INNEN.search(umfeld):
                    return name
    return ""


def getriebe(feld: str, titel: str, beschreibung: str, variante: str) -> str:
    """'Schaltgetriebe', 'Automatik' oder ''."""
    for text in (feld or "", titel or "", (beschreibung or "")[:4000]):
        s, a = SCHALTER.search(text), AUTOMATIK.search(text)
        if s and not a:
            return "Schaltgetriebe"
        if a and not s:
            return "Automatik"
    if (variante or "") == "Z06":  # Die C5 Z06 gab es nur mit Schaltgetriebe
        return "Schaltgetriebe"
    return ""


def ausstattung(titel: str, beschreibung: str, profil: str = "c5") -> list[str]:
    text = f"{titel or ''}\n{(beschreibung or '')[:6000]}"
    liste = _S197_MUSTER if profil in ("s197", "s550") else _BMW_MUSTER if (profil or "").startswith("bmw") \
        else _AUDI_MUSTER if (profil or "")[:2] in ("s4", "s5", "s6") else _AUSST_MUSTER
    return [name for name, muster in liste if muster.search(text)]


def angebotsart(art: str) -> str:
    a = (art or "").lower()
    if "auktion" in a or "auction" in a:
        return "Auktion"
    if "verhandlung" in a or a.startswith("vb") or "preisvorschlag" in a:
        return "Verhandlungsbasis"
    return "Festpreis"
