"""Wertet den Inseratstext aus: Ausstattung, Mängel, Reparaturen/Neuteile, Umbauten, Pluspunkte.

Arbeitet mit Stichwörtern in vielen Sprachen (DE, EN, NL, FR, PL, CZ/SK, SE/NO/DK, HU, RO, BG).
Zu jedem Fund wird der Originalsatz als Beleg mitgeliefert – die Erkennung ist eine Hilfe,
kein Gutachten. Verneinungen ("kein Rost", "no leaks") werden erkannt und als Pluspunkt gewertet.
"""
import re

# ---------------------------------------------------------------- Ausstattung
AUSSTATTUNG = [
    ("Head-up-Display", r"\bhud\b|head[- ]?up"),
    ("Klimaautomatik", r"klimaautomatik|climate control|climatronic|automatic climate|dual[- ]zone|2-zonen|2 ?zone|klimatizace automatick|klimatyzacja automatyczna|acc 2 klimat|klimaanlæg automatisk|automatische airco|clim(?:atisation)? auto"),
    ("Klimaanlage", r"klimaanlage|\bklima\b|air[- ]?condition\w*|\ba/?c\b|\bairco\b|klimatizace|klimatyzacja|klimatizácia|luftkonditionering|\bac\b|klimaanlegg|clim\b|légkondi"),
    ("Lederausstattung", r"leder|leather|\bleer\b|lederen|cuir|skóra|skórzan\w*|kůže|kožen\w*|koža|skinn|läder|nahka|bőr"),
    ("Elektrische Sitze", r"(?:power|elektr\w*|el\.?)[- ]?(?:seat|sitz|stoel|fotel|sedad|säte|sete|sæde)\w*|sitze elektr\w*|power driver seat|elektrické sedad\w*"),
    ("Memory-Sitze/-Spiegel", r"memory"),
    ("Tempomat", r"tempomat|cruise ?control|farthållare|fartsholder|tempomat\w*"),
    ("Bose-Soundsystem", r"\bbose\b"),
    ("Navigation", r"\bnavi\w*|\bgps\b"),
    ("Bluetooth/Handy-Anbindung", r"bluetooth|apple carplay|android auto|carplay"),
    ("Targadach (abnehmbar)", r"targa|removable (?:roof|top|panel)|abnehmbares dach|uitneembaar dak|zdejmowan\w* dach|sundávací|targatak|targatag"),
    ("Glasdach/transparentes Dach", r"(?:transparent|translucent|glass|glas|tinted) (?:roof|top|dach|panel)|glasdach|dual roof|panoramadach|schiebedach"),
    ("Elektrisches Verdeck", r"power (?:convertible )?top|elektr\w* verdeck|elektrische kap|power soft ?top"),
    ("Z51-Sportfahrwerk", r"\bz-?51\b|sportfahrwerk|sportovní podvozek|sport suspension"),
    ("Magnetic Ride (F55)", r"magnetic (?:selective )?ride|\bf55\b|magnetic ride control"),
    ("Selective Ride (F45)", r"selective (?:real[- ]time )?(?:damping|ride)|\bf45\b"),
    ("Xenon-Scheinwerfer", r"xenon|\bhid\b|high intensity discharge"),
    ("Nebelscheinwerfer", r"fog ?(?:lights|lamps)|nebelscheinwerfer|mistlamp|przeciwmgieln\w*|mlhovk\w*|dimljus|tåkelys"),
    ("Alu-/Sportfelgen", r"alloy|alufelg\w*|leichtmetall\w*|lichtmetal\w*|alu\w* (?:wheels|felgen|velgen|fälgar|felgi|kola|disky)|chrome wheels|polished wheels|felgi aluminiow\w*|hliníkov\w* (?:kola|disky)"),
    ("Tieferlegung", r"tiefergelegt|tieferlegung|lowered|verlaagd|obniżon\w*"),
    ("Sportauspuff", r"sportauspuff|sport ?exhaust|corsa|borla|magnaflow|flowmaster|sportavgas|sportuitlaat|x-?pip\w*"),
    ("Anhängerkupplung", r"anhängerkupplung|tow ?hitch|trekhaak|dragkrok"),
    ("Einparkhilfe", r"\bpdc\b|einparkhilfe|parksensor\w*|park(?:ing)? (?:sensor|assist)|parkeersensor\w*|czujniki parkowania|parkovací senzor\w*|backsensor"),
    ("Rückfahrkamera", r"rückfahrkamera|backup camera|rear ?view camera|achteruitrijcamera|kamera cofania|backkamera|ryggekamera"),
    ("Alarmanlage", r"alarm\w*|security system|diebstahl\w*"),
    ("Keyless/Fernbedienung", r"keyless|remote (?:entry|keyless)|funkfernbedienung|fjärrstyrt centrallås"),
    ("Traktionskontrolle/Active Handling", r"traction control|traktionskontroll\w*|active handling|\basr\b|\besp\b|antispin"),
    ("Sitzheizung", r"sitzheizung|heated seats|stoelverwarming|podgrzewane fotele|vyhřívan\w* sedad\w*|sätesvärme|setevarme"),
    ("Tempomat", r"geschwindigkeitsregelanlage"),
]

# ---------------------------------------------------------------- Mängel
VERNEINUNG = re.compile(
    r"(?:\b(?:no|not|never|zero|without|kein\w*|nicht|ohne|nie|niemals|geen|niet|zonder|aucun\w*|sans|pas de|brak|bez|"
    r"žádn\w*|nemá|ingen|inte|ikke|uden|nincs|fără|няма|free of)\b[^.!?\n]{0,25})$", re.I)
NACHGESTELLT_FREI = re.compile(r"^[\s-]*(?:frei|free|fri|vrij|wolny|-?frei)\b", re.I)

MAENGEL = [
    ("Rost", r"\brost(?!,? (?:broms|bromsar|och))(?:\w*)|\brust(?:y|ed|ing|s)?\b|\broest\w*|\brdz[ay]\w*|koroz\w*|\brez\b|rozsdá\w*|rugin\w*|ruost\w*"),
    ("Undichtigkeit / Ölverlust", r"\bleak\w*|undicht\w*|ölverlust|oil ?leak|\blekkage\b|\blekt\b|olielek\w*|wyciek\w*|únik\w*|teče|olieverlies|läcker olja|oljeläck\w*|lekker olje|oljelekk\w*"),
    ("Kontrollleuchte an", r"check engine|motorkontroll\w*|\bcel\b|\bmil\b light|warning light|warnleuchte|kontrolka|lampka|\babs light|service .{0,15}light|airbag light|kontrollampa|varsellampe"),
    ("Etwas defekt / funktioniert nicht", r"defekt\w*|\bdefect\w*|broken|kaputt|not work\w*|doesn'?t work|does not work|inoperable|funktioniert nicht|geht nicht|werkt niet|kapot|nie działa|nefunguj\w*|nefunkční|fungerar inte|(?<!på)virker ikke|fungerer ikke|trasig|ödelagd|nem működik|nu funcționează"),
    ("Reparatur nötig", r"needs? (?:work|repair|attention|tlc|paint|new|a new|some)|requires? (?:work|repair)|\bbraucht\b|benötigt (?:neue|eine)|muss (?:gemacht|erneuert|repariert)|reparaturbedürftig|moet (?:nog|gerepareerd)|wymaga\w*|do naprawy|potřebuje|vyžaduje|behöver (?:åtgärd|lagas|bytas)|trenger (?:reparasjon|ny)|kräver"),
    ("Geräusche", r"noise|geräusch\w*|klappert|klopf\w*|knock(?:ing|s)?\b(?! ?sensors?)|ticking|lifter tick|rattle|squeak|quietsch\w*|whine|pfeif\w*|tikt|hałas\w*|klepe|hluk|ljud från|lyd fra"),
    ("Lackschäden / Kratzer / Dellen", r"scratch\w*|kratzer|krassen?|rysy|rysk\w*|škrábn\w*|\bdents?\b|\bdented\b|\bdelle\w*|\bdeuk\w*|door[- ]dings?|wgniec\w*|promáčk\w*|buckl\w*|stone chips?|steinschl\w*|chips? in|clear ?coat (?:peel|fail)\w*|lack ?schäd\w*|paint (?:damage|issues|fade\w*)|faded|verblasst|ausgeblichen|lackskad\w*|lakkskade\w*"),
    ("Risse / Verschleiß innen", r"\bcrack(?:s|ed)?\b|\briss\w*|\btears? (?:in|on)\b|(?<!senzor )\btorn\b|bolster wear|worn|abgenutzt|verschlissen|abgewetzt|scheur\w*|versleten|przetarc\w*|pęknię\w*|prask\w*|(?<!senzor )opotřeben\w*|sliten|slitt"),
    ("Unfall/Schaden erwähnt", r"accident|unfall\w*|schaden|damage[ds]?|beschädig\w*|ongeval|schade|wypad\w*|uszkodzenie|(?<!be)\bnehod\w*|poškozen\w*|\bbouran\w*|olycka|skada\w*|krock\w*|skade\w*|baleset|accident\w*|avarie"),
    ("Flut-/Hagel-/Feuerschaden", r"flood|water damage|wasserschaden|hagel\w*|\bhail\w*|fire damage|brandschaden|burned|burnt"),
    ("Salvage/Rebuilt-Titel", r"salvage|rebuilt title|reconstructed|branded title|junk title|title issue"),
    ("Kein/abgelaufener TÜV", r"(?:ohne|kein\w*|abgelaufen\w*) (?:tüv|hu\b)|tüv abgelaufen|hu abgelaufen|no (?:mot|inspection)|bez stk|stk propadl\w*|avställd|uden syn|zonder apk|apk verlopen|geschorst"),
    ("Projekt / Bastlerfahrzeug", r"project (?:car|vehicle)|unfinished project|restoration project|projektfahrzeug|projektauto|bastlerfahrzeug|bastler\b|needs restoration|restaurierungsbedürftig|parts car|ersatzteilspender|teileträger|for parts|na części|na díly|sloopauto|opknapper|renovatieproject|renoveringsobjekt"),
    ("Läuft nicht / springt nicht an", r"does(?:n'?t| not) (?:start|run)|won'?t start|not running|non[- ]runner|springt nicht an|läuft nicht|nicht fahrbereit|start niet|rijdt niet|nie odpala|nie jeździ|nestartuje|nejede|startar inte|starter ikke"),
    ("Rauch/Qualm", r"smok(?:e|es|ing)\b(?! ?free)|\braucht\b|\bqualm\w*|blue smoke|white smoke|blauer rauch|rook uit|dym z|kouří|röker"),
    ("Lenkradschloss (bekanntes C5-Problem)", r"(?:steering )?column lock|service steering column|lenkradschloss|\becl\b|stuurslot"),
    ("Kilometerstand unklar", r"\btmu\b|true mileage unknown|not actual|exempt|tachotausch|tacho getauscht|km unklar|stand onbekend|nieznany przebieg"),
]

# ---------------------------------------------------------------- Reparaturen / Neuteile
NEU = (r"\bnew\b|\bneu\w*|replaced|erneuert|ersetzt|ausgewechselt|getauscht|gewechselt|ausgetauscht|\brebuilt|\brestored|überholt|revidiert|"
       r"refurbished|rebuild|recently (?:serviced|replaced|installed)|fresh|frisch\w*|\bnieuw\w*|vervangen|gereviseerd|"
       r"\bnow\w*|wymienion\w*|wymiana|\bnov[ýáéoéuí]\w*|vyměněn\w*|výměna|repasovan\w*|\bnya?\b|\bnye?\b|bytt\w*|utbytt|"
       r"renoverad|\buus\w*|\búj\b|cserélve|\bnoi?\b|înlocuit|ново|сменен\w*|neuwertig")
TEILE = [
    ("Reifen", r"reifen|tires?|tyres?|banden|opony|pneu\w*|pneumati\w*|däck|dekk|dæk|gumik?|anvelope|гуми"),
    ("Bremsen", r"bremse\w*|brake\w*|remmen|rem(?:blokken|schijven)|hamul\w*|brzd\w*|klocki|bromsar|bremser|fékek?|frâne|спирачк\w*|rotors?|pads?\b"),
    ("Kupplung", r"kupplung|clutch|koppeling|sprzęgł\w*|spojk\w*|koppling|clutch kit|kuplung|ambreiaj"),
    ("Batterie", r"batterie|battery|accu\b|akumulator|baterie|batteri|akkumulátor|akkumulator"),
    ("Wasserpumpe", r"wasserpumpe|water ?pump|waterpomp|pompa wody|vodní pumpa|vattenpump|vannpumpe"),
    ("Kühler/Kühlsystem", r"kühler|radiator|chłodnic\w*|chladič|kylare|kjøler|condensor|kondensator|thermostat"),
    ("Verdeck", r"verdeck|(?:convertible |soft ?)top|\bkap\b|dach (?:materiał|płócienn)|střecha|sufflett|kalesje"),
    ("Stoßdämpfer/Fahrwerk", r"stoßdämpfer|shocks?\b|struts?|schokdemper\w*|amortyzator\w*|tlumič\w*|stötdämpare|støtdemper\w*|fahrwerk|suspension|ophanging|zawieszeni\w*|podvozek"),
    ("Zündkerzen/Zündkabel", r"zündkerze\w*|spark ?plugs?|bougies?|świec\w*|svíčk\w*|svick\w*|tändstift|tennplugg\w*|plug wires|zündkabel|kabely"),
    ("Öl/Inspektion", r"ölwechsel|oil change|inspektion|service\b|serviced|servicad|servis\w*|onderhoudsbeurt|beurt|olej\w*|oleje|\boil\b|\böl\b|filter|filtry"),
    ("Benzinpumpe", r"(?:benzin|kraftstoff)pumpe|fuel pump|brandstofpomp|pompa paliwa|palivov\w* čerpadl\w*|bränslepump"),
    ("Lichtmaschine/Anlasser", r"lichtmaschine|alternator|dynamo|anlasser|starter\b|startmotor|rozrusznik|alternátor"),
    ("Getriebe", r"getriebe|transmission|gearbox|versnellingsbak|skrzyni\w*|převodovk\w*|växellåda|girkasse|váltó|cutie de viteze"),
    ("Motor", r"\bmotor(?:en|s)?\b|\bengine\b|silnik"),
    ("Lack/Neulackierung", r"lack\w*|repaint\w*|paint(?:ed|job)?\b|gespoten|overgespoten|lakier\w*|lak\b|lakk\w*|fényez\w*|vops\w*"),
    ("Auspuff/Kat", r"auspuff|exhaust|uitlaat|wydech|výfuk|avgas|eksos|katalysator|catalytic"),
    ("Lenkradschloss (Rückruf)", r"column lock|lenkradschloss|\becl\b|stuurslot"),
    ("Scheinwerfermotoren", r"headlight motors?|scheinwerfermotor\w*|koplampmotor\w*"),
    ("Sitze/Polster", r"seat covers?|bolster|sitzbezug\w*|polster\w*|bekleding|tapicerk\w*|čalouněn\w*|klädsel"),
    ("Steuergeräte/Elektrik", r"ebcm|\bpcm\b|steuergerät|\becu\b|body control|kabelbaum|wiring"),
    ("Klimaanlage", r"klimakompressor|klimaanlage|a/?c compressor|ac system|airco|klimatizace|klimatyzacj\w*|kompressor till ac"),
    ("Kraftstoffsystem", r"einspritzdüse\w*|injectors?|verstuiver\w*|wtryski\w*|vstřikov\w*"),
]

# ---------------------------------------------------------------- Umbauten
UMBAUTEN = [
    ("Nockenwelle (Cam)", r"\bcam(?:med|shaft)?\b(?! ?(?:position\w*|sensor))|nockenwelle|nokkenas|wałek rozrz\w*|vačk\w*|kamaxel|kamaksel"),
    ("Fächerkrümmer/Headers", r"headers|fächerkrümmer|long ?tubes?|spruitstuk|kolektor\w* wydech\w*|svody|grenrör"),
    ("Kompressor/Turbo", r"supercharg\w*|(?<!klima)(?<!a/c )(?<!ac )kompressor(?!-?/? ?(?:aufblas|set))|(?<!klima)(?<!a/c )(?<!ac )(?<!air )compressor(?! de clim)|turbo\w*|procharg\w*|vortech|magnuson|twin[- ]turbo"),
    ("Ansaugung / Tuning", r"cold air (?:intake|induction)|ram air|\bcai\b|fast ?(?:102|92|intake)|ls6 intake|\blt[r]s? (?:intake|manifold)|ported throttle body|\b\d{2,3} ?mm throttle body|\btuned\b|custom tune|dyno[- ]tuned|chip ?tuning|software ?tun\w*|tuning ?software|abstimmung|leistungssteigerung|\bdyno\w*"),
    ("Motorumbau (Stroker/LS-Swap)", r"stroker|ls[2367] ?(?:swap|motor|engine|heads)|ported heads|cnc heads|aftermarket heads|(?:afr|trick flow|tfs|prc) heads|bearbeitete zylinderköpfe"),
    ("Sportauspuff", r"sportauspuff|sport ?exhaust|corsa|borla|magnaflow|flowmaster|cat[- ]?back|x-?pipe|racekatalysator\w*|sportavgas"),
    ("Fahrwerk/Tieferlegung", r"coilover\w*|gewindefahrwerk|lowered|tiefergelegt|verlaagd|obniżon\w*|sänkt|senket|sway bars?|stabilisator\w*"),
    ("Andere Felgen", r"aftermarket wheels|nicht original\w* felgen|zoll ?felgen|(?:19|20|21|22)[\"”](?:/(?:19|20|21|22)[\"”])?\s*(?:wheels|felgen|fälgar|velgen|felgi)|(?:19|20|21|22) ?(?:inch|zoll|tum) (?:wheels|felgen|fälgar)"),
    ("Optik-Umbau (Bodykit/Widebody)", r"wide ?body|bodykit|body kit|(?<!integriert)(?:gt[- ]?flügel|carbon[- ]?spoiler|spoiler (?:nachgerüstet|aftermarket|added))|z06 (?:look|style|optik)|grand sport (?:look|optik)|c5-?r (?:look|style)"),
    ("Umbau allgemein", r"\bmodified|modifiziert|umgebaut|tuned|getuned|aangepast|modyfikac\w*|upravov\w*|ombyggd|modifisert|mods\b"),
]

# ---------------------------------------------------------------- Pluspunkte / Historie
PLUS = [
    ("Unfallfrei", r"unfallfrei|accident[- ]free|no accidents?|schadevrij|bezwypadkow\w*|nebourané|nehavarovan\w*|olycksfri|skadefri|clean carfax|nincs baleset"),
    ("Scheckheft / Belege", r"scheckheft|service ?(?:history|records|book)|wartungsnachweis\w*|rechnungen|belege|receipts|onderhoudsboekje|onderhoudshistorie|książka serwisow\w*|servisní knížk\w*|servicebok|servicehistorikk|servisovan\w*|pravidelný servis|documented"),
    ("Wenige Vorbesitzer", r"one owner|1 owner|single owner|1\. ?hand|erste hand|erstbesitz|2\. ?hand|zweite hand|two owners|1e eigenaar|eerste eigenaar|pierwszy właściciel|1\. ?majitel|2\. ?majitel|en ägare|första ägare|1 eier|én ejer|egy tulajdonos"),
    ("Garagenwagen", r"garage[- ]?(?:kept|stored|gepflegt|wagen|fahrzeug)|garagiert|garagenauto|winter ?(?:stored|storage|garage|lager\w*)|stalling|garażowan\w*|garážovan\w*|garageförvarad|vinterlagr\w*"),
    ("Nichtraucher", r"nichtraucher|non[- ]?smok\w*|niet[- ]?roker|niepal\w*|nekuřá\w*|rökfri|røykfri"),
    ("Originalzustand", r"all original|original condition|originalzustand|unrestored|unverbastelt|original paint|originallack|survivor|origineel|oryginaln\w*|originální stav|originalskick|originalstand"),
    ("Carfax/Autocheck vorhanden", r"carfax|autocheck"),
    ("Frischer TÜV / Prüfung", r"tüv neu|neuer tüv|hu neu|frische hu|tüv bis|hu bis|tüv \d{1,2}/\d{2,4}|new (?:mot|inspection)|stk do|stk \d|apk tot|nieuwe apk|besiktigad|eu[- ]godkjent|nysynet"),
    ("H-Kennzeichen / Oldtimer-Zulassung", r"h-kennzeichen|h-zulassung|oldtimerzulassung|historic plates|veteran"),
    ("Deutsche/EU-Erstauslieferung", r"deutsche auslieferung|deutsches fahrzeug|eu[- ]version|eu verze|europa ?modell|origineel nederlands|svensksåld|norsk(?:solgt|levert)|polski salon|dovoz z německa"),
]

# Wie ein verneinter Mangel als Pluspunkt heißt ("kein Rost" -> "Kein Rost")
VERNEINT_NAME = {
    "Rost": "Kein Rost", "Undichtigkeit / Ölverlust": "Keine Undichtigkeiten", "Kontrollleuchte an": "Keine Warnleuchten",
    "Etwas defekt / funktioniert nicht": "Alles funktioniert", "Reparatur nötig": "Keine Reparaturen nötig",
    "Geräusche": "Keine Geräusche", "Lackschäden / Kratzer / Dellen": "Keine Lackschäden",
    "Risse / Verschleiß innen": "Kein Verschleiß innen", "Unfall/Schaden erwähnt": "Unfallfrei",
    "Flut-/Hagel-/Feuerschaden": "Kein Flut-/Hagelschaden", "Salvage/Rebuilt-Titel": "Kein Salvage-Titel",
    "Läuft nicht / springt nicht an": "Läuft einwandfrei",
}

_AUSST = [(n, re.compile(m, re.I)) for n, m in AUSSTATTUNG]
_MAENGEL = [(n, re.compile(m, re.I)) for n, m in MAENGEL]
_NEU = re.compile(NEU, re.I)
_TEILE = [(n, re.compile(m, re.I)) for n, m in TEILE]
_UMBAU = [(n, re.compile(m, re.I)) for n, m in UMBAUTEN]
_PLUS = [(n, re.compile(m, re.I)) for n, m in PLUS]

# Textstücke, die NICHT über das Auto sind (Händlerwerbung, Garantie-, Finanzierungs-Floskeln)
_FLOSKEL = re.compile(r"garantie|warranty|financ\w*|finanzier\w*|leasing|inzahlung\w*|in zahlung|ankauf|wir kaufen|we buy|trade[- ]?in|"
                      r"we offer|wir bieten|bieten wir|disclaimer|haftung|all vehicles|alle fahrzeuge|"
                      r"subject to|irrtümer|errors and omissions|shipping|transport|versand|zoll|"
                      r"ersatzteil\w* (?:liefer|shop)", re.I)


def _saetze(text: str) -> list[str]:
    teile = re.split(r"(?<=[^\d\s][.!?])\s+|\n+|\s[•\-–*]\s|(?<=\w)\s?\*\s?(?=\w)", text or "")
    return [s.strip(" -•*\t") for s in teile if len(s.strip()) > 3]


def _kurz(satz: str, m: re.Match, laenge: int = 170) -> str:
    if len(satz) <= laenge:
        return satz
    start = max(0, m.start() - laenge // 2)
    stueck = satz[start:start + laenge]
    return ("…" if start else "") + stueck + ("…" if start + laenge < len(satz) else "")


def _verneint(satz: str, m: re.Match) -> bool:
    if re.search(r"(?:frei|free|fri|fritt|frit|vrij|loos)$", m.group(0), re.I):  # "rostfrei", "unfallfrei", "leak-free"
        return True
    return bool(VERNEINUNG.search(satz[:m.start()]) or NACHGESTELLT_FREI.match(satz[m.end():]))


# Modelle, die ab Werk Kompressor/Turbo haben -> "Kompressor/Turbo" ist dort kein Umbau
SERIE_AUFGELADEN = re.compile(r"\b(?:s4|s5|s6|535|540|z06|zr1|gt500|shelby|5er|5-serie|series 5|seria 5)\b", re.I)


def analysieren(text: str, ausstattung_liste=(), titel: str = "") -> dict:
    """Ergebnis: {"au": [...], "ma": [[Thema, Beleg]], "re": [[Teil, Beleg]], "um": [[…]], "pl": [[…]]}"""
    erg = {"au": [], "ma": [], "re": [], "um": [], "pl": []}
    gesehen = {k: set() for k in erg}

    def dazu(art, name, beleg=""):
        if name not in gesehen[art]:
            gesehen[art].add(name)
            erg[art].append([name, beleg] if art != "au" else name)

    # Ausstattung aus der Liste der Seite und aus dem Text
    alles_au = " | ".join(ausstattung_liste) + " | " + (titel or "") + " | " + (text or "")
    for name, muster in _AUSST:
        if muster.search(alles_au):
            dazu("au", name)
    if "Klimaautomatik" in gesehen["au"]:
        erg["au"] = [x for x in erg["au"] if x != "Klimaanlage"]

    for satz in _saetze(text):
        if _FLOSKEL.search(satz) and not re.search(r"corvette|c5|motor|engine", satz, re.I):
            continue
        # Reparaturen / neue Teile: "neu" + Teil im selben Satz
        neu = _NEU.search(satz)
        if neu:
            for name, muster in _TEILE:
                m = muster.search(satz)
                if m and abs(m.start() - neu.start()) < 90:
                    dazu("re", name, _kurz(satz, m))
        for name, muster in _MAENGEL:
            m = muster.search(satz)
            if not m:
                continue
            if name == "Rost" and re.search(r"composite|fiberglass|kunststoff|glasfaser|fibreglass|rostfritt|stainless", satz, re.I):
                continue
            if _verneint(satz, m):
                if name in VERNEINT_NAME:
                    dazu("pl", VERNEINT_NAME[name], _kurz(satz, m))
            elif name == "Lenkradschloss (bekanntes C5-Problem)" and neu:
                continue  # wurde erneuert -> steht bei Reparaturen
            elif name == "Unfall/Schaden erwähnt" and re.search(r"carfax|autocheck|history report", satz, re.I) \
                    and not re.search(r"reported|gemeldet|minor|leicht", satz, re.I):
                continue
            else:
                dazu("ma", name, _kurz(satz, m))
        for name, muster in _UMBAU:
            m = muster.search(satz)
            if m and not _verneint(satz, m):
                dazu("um", name, _kurz(satz, m))
        for name, muster in _PLUS:
            m = muster.search(satz)
            if m:
                dazu("pl", name, _kurz(satz, m))
    # "Umbau allgemein" weglassen, wenn schon Genaueres da ist
    if SERIE_AUFGELADEN.search(titel or ""):
        erg["um"] = [x for x in erg["um"] if x[0] != "Kompressor/Turbo"]
    if len(erg["um"]) > 1:
        erg["um"] = [x for x in erg["um"] if x[0] != "Umbau allgemein"]
    return {k: v for k, v in erg.items() if v}
