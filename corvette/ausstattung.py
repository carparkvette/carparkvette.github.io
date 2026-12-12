"""Erkennt Farbe, Getriebe und Ausstattung aus den Inseratsdaten (für die Filter).

Die Seiten liefern das sehr unterschiedlich (oder gar nicht). Darum wird zuerst das
eigene Feld der Seite genommen, sonst Titel und Beschreibung durchsucht – in vielen
Sprachen. Ergebnis ist immer ein einheitlicher deutscher Begriff.
"""
import re

# Reihenfolge wichtig: spezielle Farbnamen zuerst
FARBEN = [
    ("Rot", r"torch red|magnetic red|dark red|burgundy|bordeaux|maroon|crimson|garnet|red|rouge|rosso|rojo|vermelho|"
            r"czerwon\w*|červen\w*|piros|ro[sș]u|röda?|rød[te]?|rood|punainen|червен\w*|"
            r"(?!\w*(?:brot|schrot|karot|protok|torot))\w{0,12}rot(?:e[rsmn]?)?"),
    ("Braun", r"brown|marrone|marr[oó]n|castanho|brąz\w*|hněd\w*|hned\w*|barna|bruin|ruskea|кафяв\w*|"
              r"\w{0,12}braun(?:e[rsmn]?)?"),
    ("Schwarz", r"black|noir|nero|negro|preto|czarn\w*|čern\w*|fekete|negru|svarta?|zwart|musta|черен|"
                r"\w{0,14}schwarz(?:e[rsmn]?)?"),
    ("Weiß", r"speedway white|arctic white|white|blanc(?:he)?|bianco|blanco|branco|biał\w*|bíl\w*|biel\w*|fehér|vita?|hvit|hvid|wit|"
             r"valkoinen|бял|\w{0,12}wei(?:ß|ss)(?:e[rsmn]?)?"),
    ("Silber", r"sebring silver|quicksilver|silver|argent\w*|plata|prata|srebrn\w*|stříbr\w*|strieborn\w*|ezüst|argintiu|sølv|"
               r"zilver|hopea|сребрист\w*|\w{0,12}silber(?:n|ne[rsmn]?)?"),
    ("Grau", r"light pewter|pewter|spiral gr[ae]y|charcoal|graphite|gunmetal|gr[ae]y|gris|grigio|cinza|szar\w*|šed\w*|"
             r"szürke|grå|grijs|harmaa|сив|anthra\w*|graphit\w*|\w{0,14}grau(?:e[rsmn]?)?"),
    ("Blau", r"nassau blue|electron blue|le mans blue|navy|turquoise|blue|bleu|blu|azul|niebiesk\w*|modr\w*|kék|albastru|blå|"
             r"blauw|sininen|син|türkis|\w{0,12}blau(?:e[rsmn]?)?"),
    ("Gelb", r"millennium yellow|yellow|jaune|giallo|amarillo|amarelo|żółt\w*|žlut\w*|sárga|galben|geel|keltainen|жълт|"
             r"\w{0,12}gelb(?:e[rsmn]?)?"),
    ("Grün", r"bowling green|racing green|green|vert|verde|zielon\w*|zelen\w*|zöld|grön|grøn|groen|vihreä|зелен|"
             r"\w{0,12}gr(?:ü|ue)n(?:e[rsmn]?)?"),
    ("Orange", r"orange|arancio\w*|naranja|laranja|pomarańcz\w*|oranžov\w*|narancs\w*|portocaliu"),
    ("Lila", r"radar purple|purple|violett?|viola|morado|fiolet\w*|fialov\w*|lila"),
    ("Gold/Beige", r"champagne|champagner|gold|beige|bronze|tan|złot\w*|zlat\w*|arany"),
]

# Hinweise, dass eine Farbe NICHT die Außenfarbe ist (Leder/Innenraum, Dach, Felgen, Bremssättel, Streifen …)
_INNEN = re.compile(r"(leather|leder|interior|innen|cuir|pelle|skóra|kůže|bőr|piele|skinn|stoffa|cloth|top\b|verdeck|dach|roof|"
                    r"wheels?\b|felge|rims?\b|caliper|bremss[äa]ttel|stripe|streifen|folie|wrap|emblem|logo|spiegel|mirror|"
                    r"sitz|seats?\b|teppich|carpet|nähte|stitch|himmel|headliner|lenkrad|tacho|gauge|haube|hood|"
                    r"grille|kühlergrill|grill\b|belts?\b|gurte?\b|bumper|stoßstange|trim\b|accents?\b|naht|piping|"
                    r"dashboard|armaturen|instrument|panel|font|text|background|hintergrund)", re.I)
# Ausdrücklich angegebene Lackfarbe ("Farbe: Schwarz", "Exterior color: Red", "Kolor: czarny" …)
_FARB_ANGABE = re.compile(r"(?:au(?:ß|ss)enfarbe|lackfarbe|farbe(?:\s+au(?:ß|ss)en)?|lackierung|exterior colou?r|ext\.?\s*colou?r|"
                          r"body colou?r|paint(?:\s+colou?r)?|colou?r|kolor(?:\s+nadwozia)?|barva(?:\s+karoserie)?|farba|färg|farge|"
                          r"farve|kleur|couleur(?:\s+ext[ée]rieure)?|colore(?:\s+esterno)?|väri|szín|culoare|цвят)"
                          r"\s*[:=]\s*([^\n|·;,()]{2,40})", re.I)


_ALLE_FARBEN = re.compile("|".join(rf"(?P<f{i}>\b(?:{m})\b)" for i, (_, m) in enumerate(FARBEN)), re.I)
# Wörter, die wie Farben aussehen, aber keine sind (Bluetooth, Orange County, Green Belt …)
_KEINE_FARBE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+|blue ?tooth|blue ?print|\{[^}]*\}|orange county|"
                          r"black ?(?:book|friday|list)|white ?(?:glove|list|paper)|green ?(?:belt|card)|gold ?(?:card|member)", re.I)


def _farben(text: str):
    """Alle Farbnennungen im Text in der Reihenfolge, in der sie dastehen: [(Name, Treffer)]."""
    for m in _ALLE_FARBEN.finditer(text or ""):
        yield FARBEN[int(m.lastgroup[1:])][0], m


def _farbe_in(text: str) -> str:
    return next((name for name, _ in _farben(text)), "")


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
    ("Magnetic Ride (F55)", r"magnetic (?:selective )?ride|\bf55\b|\bmrc\b|magnetic ride control"),
    ("Fahrwerk F45 (Selective Ride)", r"selective (?:real time )?damping|\bf45\b"),
    ("Glasdach", r"glass roof|glass top|clear top|see[- ]through (?:roof|top)|glasdach|transparent\w* (?:roof|top|dach)|dual roof"),
    ("Navigation", r"\bnavi\w*|\bnawigac\w*|\bgps\b"),
    ("Sportsitze", r"sports? seats?|sportsitz\w*|sport-sitz\w*|sport-?schalensitz\w*|competition[- ]?(?:seats?|sitz\w*)|recaro|fotele sportowe|sportstol\w*"),
    ("3LT/4LT-Paket", r"\b[34]\s?lt\b|\b[34]lt\s?(?:paket|package|pkg)"),
    ("2LT-Paket", r"\b2\s?lt\b"),
    ("Klappenauspuff (NPP)", r"\bnpp\b|dual[- ]mode exhaust|performance exhaust|klappenauspuff|klappen-?abgas\w*|bi-?mode exhaust"),
    ("Umbau/Tuning", r"\bcammed\b|\bcam\s?(?:shaft|swap|upgrade|kit)\b|\bbig cam\b|nockenwelle|headers|fächerkrümmer|stroker|ls[237]\s?(?:swap|motor|engine)|"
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
    ("M Sportpaket", r"\bm[- ]?sport(?:paket|packet|pakiet|pack|package|line)?\b|\bm[- ]?paket|\bm[- ]?pack\b|\bm[- ]?pakiet|\bmsport"),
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
    ("Keramikbremse", r"keramik(?!\w*(?:versiegel|beschicht|schutz|coat|pflege|lack))|ceramic(?![- ]?(?:coat|pro\b|protect|seal|tint))|carbon[- ]?ceramic"),
    ("Dynamiklenkung", r"dynamiklenkung|dynamic steering"),
    ("Panoramadach / Schiebedach", r"panorama|schiebedach|glasdach|sunroof|moonroof|szyberdach"),
    ("Standheizung", r"standheiz|webasto|parking heater|standvärme|värmare"),
    ("Abstandstempomat (ACC)", r"\bacc\b|abstandstempomat|adaptive cruise|abstandsregel"),
    ("Nachtsicht", r"night ?vision|nachtsicht"),
    ("Carbon-Paket", r"carbon"),
    ("Black Edition / Competition", r"black edition|\bcompetition\b|\bexclusive\b"),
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


def _innen_bezogen(satz: str, treffer) -> bool:
    """Gehört die Farbe zum Innenraum/Felgen …? ("black leather", "Leder schwarz").
    Steht zwischen Farbe und Innen-Wort noch eine andere Farbe, gehört das Innen-Wort zu dieser
    ("Burgundy with tan interior" -> Burgundy ist außen)."""
    for i in _INNEN.finditer(satz, max(0, treffer.start() - 25), min(len(satz), treffer.end() + 25)):
        zwischen = satz[treffer.end():i.start()] if i.start() >= treffer.end() else satz[i.end():treffer.start()]
        if not _farbe_in(zwischen) and "," not in zwischen:
            return True
    return False


def farbe(feld: str, titel: str, beschreibung: str, *weitere: str) -> str:
    """Einheitliche Außenfarbe oder ''.
    Reihenfolge: Farbfeld der Seite > ausdrückliche Angabe im Text ("Farbe: …") > Titel > Beschreibung.
    weitere: zusätzliche Texte (z. B. deutsche Übersetzung)."""
    if feld and _farbe_in(feld):
        return _farbe_in(feld)
    texte = [_KEINE_FARBE.sub(" ", w or "") for w in (beschreibung, *weitere)]
    titel = _KEINE_FARBE.sub(" ", titel or "")
    for text in texte:
        for m in _FARB_ANGABE.finditer(text[:6000]):
            if _INNEN.search(text[max(0, m.start() - 20):m.start()]):
                continue   # "Innenausstattung Farbe: Schwarz"
            wert = re.split(r"\b(?:interior|interieur|innen\w*|int\.|polster\w*|upholstery)\b", m.group(1), flags=re.I)[0]
            for name, treffer in _farben(wert):
                if not _innen_bezogen(wert, treffer):
                    return name
    for name, treffer in _farben(titel):
        if not _innen_bezogen(titel, treffer):
            return name
    # In der Beschreibung die zuerst genannte Farbe, die nicht beim Leder/Innenraum/Felgen … steht
    for text in texte:
        for satz in re.split(r"[.\n;|•!]", text[:4000]):
            for name, treffer in _farben(satz):
                if not _innen_bezogen(satz, treffer):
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


# Verneinung kurz vor dem Begriff: "ohne Navi", "kein HUD", "no sunroof", "bez nawigacji" …
_VERNEINT = re.compile(r"(?:\bohne|\bkein\w*|\bnicht|\bno\b|\bnot\b|\bwithout|\bbez\b|\bbrak\w*|\bnie\b|\bsans\b|\bsenza\b|"
                       r"\bsin\b|\bzonder\b|\buten\b|\butan\b|\bilman\b|\bnincs\b|\bfără\b|\bбез\b)[^.,;\n]{0,18}$", re.I)


def _gefunden(muster, text: str) -> bool:
    for m in muster.finditer(text):
        if not _VERNEINT.search(text[max(0, m.start() - 30):m.start()]):
            return True
    return False


def ausstattung(titel: str, beschreibung: str, profil: str = "c5", *weitere) -> list[str]:
    """weitere: deutsche Übersetzung und/oder die Ausstattungsliste der Seite (Liste oder Text)."""
    extra = "\n".join("\n".join(w) if isinstance(w, (list, tuple)) else (w or "") for w in weitere)
    text = f"{titel or ''}\n{(beschreibung or '')[:6000]}\n{extra[:6000]}"
    liste = _S197_MUSTER if profil in ("s197", "s550") else _BMW_MUSTER if (profil or "").startswith("bmw") \
        else _AUDI_MUSTER if (profil or "")[:2] in ("s4", "s5", "s6", "s7") else _AUSST_MUSTER
    return [name for name, muster in liste if _gefunden(muster, text)]


def angebotsart(art: str) -> str:
    a = (art or "").lower()
    if "auktion" in a or "auction" in a:
        return "Auktion"
    if "verhandlung" in a or a.startswith("vb") or "preisvorschlag" in a:
        return "Verhandlungsbasis"
    return "Festpreis"
