"""Ordnet ein Teil einer Kategorie zu und erkennt Hinweise (Carbon, ABE/ECE, nur Rennstrecke …)."""
import re

# Reihenfolge = Vorrang (erste passende Kategorie gewinnt)
KATEGORIEN = [
    ("Software", r"\bjb4\b|piggyback|\btunes?\b|\becu\b|\btcu\b|\bflash|software|credits|remap|stage\s*[123]\+?\s*(?:ecu|tune|software)"),
    ("Felgen & Räder", r"kompletträder|winterräder|sommerräder|reifen|radsatz|\bwheels?\b|\brims?\b|felge|lug\s*(?:bolt|nut)|wheel\s*(?:bolt|spacer)|spurverbreiter|hubcentric"),
    ("Auspuff", r"krümmer|katalysator|\bkat\b|abgas|schalldämpfer|endschalldämpfer|esd|msd|klappenauspuff|exhaust|cat[- ]?back|downpipe|muffler|resonator|tail\s*pipe|tips?\b|x-pipe|auspuff|valved|endrohr|mid[- ]?pipe|test\s*pipe"),
    ("Kompressor & Ansaugung", r"kompressor|luftfilter|drosselklappe|luftmassenmesser|ladeluftkühler|ultracharger|turbo\s*kit|pulley|supercharger|blower|intake|air\s*filter|throttle\s*body|bypass\s*valve|heat\s*exchanger|"
                                r"intercooler|charge\s*cool|ladeluft|ansaug|riemenscheibe|map\s*sensor|cold\s*air"),
    ("Motor intern", r"motor\s*komplett|motorblock|zylinderkopf|rumpfmotor|steuerkette|cylinder\s*head|engine\s*internals|camshaft|cam\s*(?:chain|gear|adjust|follower)|\bvalves?\b(?!\s*cover)|valve\s*spring|crank|piston|con(?:necting)?\s*rod|"
                     r"head\s*gasket|timing\s*(?:chain|kit)|nockenwelle|ventil|kurbel|kolben|pleuel|oil\s*pump|bearing|engine\s*rebuild|"
                     r"short\s*block|long\s*block|carbon\s*clean|walnut"),
    ("Motor-Anbauteile", r"motorlager|ölkühler|ölwanne|wasserpumpe|kühler|zündspule|zündkerze|einspritz|kraftstoffpumpe|thermostat|lichtmaschine|anlasser|klimakompressor|valve\s*cover|engine\s*mount|motor\s*mount|oil\s*(?:cooler|pan|catch|filter\s*housing)|catch\s*can|pcv|"
                         r"coil\s*pack|ignition\s*coil|spark\s*plug|water\s*pump|thermostat|coolant|radiator|hose|"
                         r"dogbone|drive\s*belt|serpentine|fuel\s*pump|injector|sensor|gasket|dipstick|breather|"
                         r"lpfp|hpfp|fuel\s*system|cooling|heater\s*pipe|reservoir|crankcase|expansion\s*tank"),
    ("Getriebe & Antrieb", r"schwungrad|gelenkwelle|antriebswelle|kardanwelle|differenzial|differential|verteilergetriebe|clutch|flywheel|transmission|gearbox|\bdsg\b|s\s?tronic|dl501|mechatronic|shift(?:er)?\b(?!\s*knob)|"
                           r"short\s*shift|differential|\bdiff\b|axle|cv\s*joint|drive\s*shaft|transfer\s*case|getriebe|kupplung"),
    ("Fahrwerk", r"stoßdämpfer|stossdämpfer|gewindefahrwerk|tieferlegung|achse|radlager|lenkgetriebe|stabilisator|ball\s*joint|steering\s*rack|wheel\s*bearing|dcc|air\s*(?:bag|suspension|lift)|coilover|spring|lowering|sway\s*bar|anti[- ]?roll|stabili|control\s*arm|bushing|strut|shock|damper|"
                 r"subframe|alignment|camber|toe\s*arm|end\s*link|tie\s*rod|fahrwerk|federn|querlenker|domstrebe|strut\s*brace"),
    ("Bremsen", r"bremssattel|bremsscheiben|bremsbeläge|bremsanlage|brake|rotor|caliper|\bpads?\b|bremse|bremsscheibe|stainless\s*line|big\s*brake"),
    ("Carbon & Exterieur", r"motorhaube|stoßstange|stossstange|kotflügel|spiegel|tür\b|türen|heckklappe|schweller|grill|dachspoiler|dachreling|scheibe|seitenwand|frontschürze|heckschürze|kennzeichen|zierleiste|spoiler|diffuser|splitter|lip\b|side\s*skirt|grill|grille|mirror|bumper|hood|bonnet|fender|"
                           r"canard|wing\b|trim|emblem|badge|aero|valance|cover\s*(?:carbon)?|frontlippe|heckdiffusor|seitenschweller|"
                           r"spoiler\s*cap|kühlergrill|spiegelkappe|wrap|tow\s*hook"),
    ("Innenraum", r"laderaum|rollo|kofferraum|sitze|sitzbezug|teppich|fußmatten|himmel|verkleidung|armaturenbrett|tacho|kombiinstrument|mittelkonsole|schalthebel|recaro|shift\s*knob|steering\s*wheel|paddle|pedal|seat|floor\s*mat|interior|dash|gauge|boot\s*(?:shift)?|"
                  r"schaltknauf|lenkrad|innenraum|sitz|armrest|cupholder"),
    ("Licht & Elektrik", r"steuergerät|radio|navi|mmi|cd[- ]?wechsler|lautsprecher|soundsystem|bang|kabelbaum|rückleuchte|rücklicht|nebelscheinwerfer|blinker|tagfahrlicht|kamera|einparkhilfe|pdc|headlight|tail\s*light|taillight|\bled\b|\bhid\b|xenon|bulb|lamp|light|battery|scheinwerfer|"
                         r"rückleuchte|obd|control\s*unit|cable|harness|module"),
    ("Werkzeug & Wartung", r"\btool\b|tools|\bkit\s*tool|oil\b|filter|fluid|wartung|service\s*kit|maintenance|jack|wrench"),
]
_KAT = [(n, re.compile(m, re.I)) for n, m in KATEGORIEN]

ABE = re.compile(r"\bABE\b|\bECE\b|teilegutachten|t(?:ü|ue)v|eg[- ]?genehmigung|e[- ]?pr(?:ü|ue)fzeichen|\be-?mark|"
                 r"\bkba\b|type[- ]approv|homologat", re.I)
NUR_RENN = re.compile(r"off[- ]road\s*(?:use\s*)?only|for\s*(?:race|racing|competition)\s*(?:use\s*)?only|not\s*legal\s*for\s*(?:sale|use)|"
                      r"nur\s*f(?:ü|ue)r\s*(?:den\s*)?(?:rennsport|motorsport)|not\s*street\s*legal", re.I)
CARBON = re.compile(r"carbon|kohlefaser|cfrp|\bcf\b|dry\s*carbon", re.I)
GEBRAUCHT = re.compile(r"\bused\b|gebraucht|pre[- ]owned|\bopen\s*box\b|refurb|b-ware|rücklÄufer|second\s*hand", re.I)


def kategorie(titel: str, typ: str, tags: list) -> str:
    # zuerst nur Titel + Produkttyp (genauer), dann Tags dazu
    for text in (f"{titel} | {typ or ''}", f"{titel} | {typ or ''} | {' '.join(tags or [])}"):
        for name, muster in _KAT:
            if muster.search(text):
                return name
    return "Sonstiges"


def hinweise(titel: str, text: str) -> dict:
    t = f"{titel}\n{text[:8000]}"
    return {
        "carbon": bool(CARBON.search(titel)),
        "abe": bool(ABE.search(t)),
        "renn": bool(NUR_RENN.search(t)),
        "gebraucht": bool(GEBRAUCHT.search(titel)),
    }
