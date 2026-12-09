"""Erkennt den Zustand eines Autos anhand von Titel und Beschreibung.

Die meisten Seiten haben kein eigenes Feld "Unfall", deshalb suchen wir
nach typischen (meist englischen) Stichwörtern. Das ist eine Schätzung –
im Zweifel immer das Originalinserat lesen!

Ergebnis ist eine von diesen Stufen (schlimmste gewinnt):
"""
import re

TOTALSCHADEN = "Totalschaden / Salvage"
UNFALL = "Unfall / Schaden"
BASTLER = "Defekt / Bastlerfahrzeug"
GEBRAUCHT = "Gebraucht"
UNFALLFREI = "Gebraucht – Clean Title"

ALLE_ZUSTAENDE = [TOTALSCHADEN, UNFALL, BASTLER, GEBRAUCHT, UNFALLFREI]

# Wörter, die eine Verneinung bedeuten ("no accidents", "accident free" ...).
# Diese Textstellen werden vor der Suche entfernt.
VERNEINUNGEN = [
    r"\bno\s*(?:reported\s+)?(?:accidents?|damages?|wrecks?|issues|flood)\b",
    r"\bnever\s+(?:been\s+)?(?:wrecked|damaged|in\s+an?\s+accident|salvaged)\b",
    r"\b(?:accident|damage)[\s-]*free\b",
    r"\bclean\s+(?:title|carfax|autocheck|history)\b",
    r"\bnot\s+(?:a\s+)?(?:salvage|rebuilt|flood)\b",
    r"\bunfallfrei\b",
    r"\bkein(?:e|en)?\s+unfall\b",
    # andere Sprachen: "ohne Schaden / unfallfrei"
    r"\bbez\s+(?:szk[oó]d\w*|wypadk\w*|uszkodze\w*)",            # PL
    r"\b(?:geen|zonder)\s+schade\b", r"\bschadevrij\b",            # NL
    r"\bnon\s+accident[ée]e?\b", r"\bsans\s+(?:accident|sinistre|choc)\b",  # FR
    r"\bnon\s+incidentat[oa]\b", r"\bmai\s+incidentat[oa]\b",      # IT
    r"\binga\s+skador\b", r"\bingen\s+skader?\b",                  # SE/NO/DK
    r"\bnem\s+(?:sérült|törött)\b", r"\bbalesetmentes\b",          # HU
    r"\bne(?:avariat|accidentat)\w*\b", r"\bfara\s+(?:accident|daune)\b",  # RO
    r"\bнеударен\b", r"\bбез\s+(?:удари|забележки)\b",              # BG
]

STICHWOERTER = {
    TOTALSCHADEN: [
        r"\bsalvage\b", r"\brebuilt\s+title\b", r"\breconstructed\b", r"\btotal(?:ed|\s+loss)\b",
        r"\bflood\b", r"\bwater\s+damage\b", r"\bfire\s+damage\b", r"\bbranded\s+title\b",
        r"\bjunk\s+title\b", r"\bcertificate\s+of\s+destruction\b", r"\btotalschaden\b",
        r"\bwirtschaftlicher\s+totalschaden\b", r"\bwasserschaden\b", r"\bbrandschaden\b",
        r"\bwaterschade\b", r"\bbrandschade\b", r"\bépave\b", r"\bvhu\b", r"\bvge\b",
        r"\bszkoda\s+całkowita\b", r"\bpo\s+powodzi\b", r"\btotalhavári\w*",
    ],
    UNFALL: [
        r"\bdamaged?\b", r"\bwreck(?:ed)?\b", r"\baccident\b", r"\bcollision\b", r"\bcrash(?:ed)?\b",
        r"\bfront[\s-]end\s+(?:hit|damage)\b", r"\brear[\s-]end(?:ed)?\b", r"\bhail\b",
        r"\bunfall(?:wagen|schaden|fahrzeug)?\b", r"\bbeschädigt\b", r"\bhagelschaden\b",
        r"\bunfallfahrzeug\b", r"\bfrontschaden\b", r"\bheckschaden\b", r"\bblechschaden\b",
        # andere Sprachen
        r"\bschade(?:auto)?\b", r"\bongeval\b", r"\bbeschadigd\b",                    # NL
        r"\baccident[ée]e?\b", r"\bsinistr[ée]e?\b", r"\bendommag[ée]e?\b",  # FR
        r"\bincidentat[oa]\b", r"\bsinistrat[oa]\b", r"\bdanneggiat[oa]\b",          # IT
        r"\bsiniestrado\b", r"\baccidentado\b",                                       # ES
        r"\bskadad\b", r"\bkrockskadad\b", r"\bskadet\b", r"\bkollisjonsskadet\b",    # SE/NO/DK
        r"\bszkod[ay]\b", r"\buszkodzon[ya]\b", r"\bpowypadkow\w*", r"\brozbit[ya]\b",  # PL
        r"\bhavarovan\w*", r"\bbouran[éeýy]\w*", r"\bpoškozen\w*",                   # CZ/SK
        r"\bsérült\b", r"\btörött\b", r"\bbalesetes\b",                               # HU
        r"\bavariat[ăa]?\b", r"\baccidentat[ăa]?\b", r"\blovit[ăa]?\b",              # RO
        r"\bудар(?:ен|ена)\b", r"\bкатастрофирал\w*",                                 # BG
    ],
    BASTLER: [
        r"\bnon[\s-]?running\b", r"\bnot\s+running\b", r"\bdoes\s*n[o']t\s+(?:run|start)\b",
        r"\bmechanic(?:'?s)?\s+special\b", r"\bproject\s+car\b", r"\bparts\s+(?:car|only)\b",
        r"\bblown\s+(?:engine|motor)\b", r"\bneeds\s+(?:engine|motor|transmission)\b",
        r"\bbastler\b", r"\bmotorschaden\b", r"\bgetriebeschaden\b", r"\bdefekt\b",
        r"\bmotorschade\b", r"\bopknapper\b", r"\bpour\s+pi[eè]ces\b", r"\bper\s+ricambi\b",
        r"\buszkodzony\s+silnik\b", r"\bna\s+części\b", r"\bnepojízdn\w*", r"\bna\s+díly\b",
        r"\bmotorhib[aá]s\b", r"\bnu\s+porne[sș]te\b", r"\bpentru\s+piese\b", r"\bза\s+части\b",
        r"\brenoveringsobjekt\b", r"\bmotorhaveri\b", r"\bdefekt\w*",
    ],
}


def bestimme_zustand(text: str, clean_title: bool | None = None,
                     schaden_hinweis: str = "") -> tuple[str, str]:
    """Gibt (Zustand, Begründung) zurück.

    text            – Titel + Beschreibung des Inserats
    clean_title     – True, wenn die Seite ausdrücklich "sauberer Titel" meldet
    schaden_hinweis – ausdrückliche Schadensangabe der Seite (z. B. bei Auktionen)
    """
    t = (text or "").lower()
    for muster in VERNEINUNGEN:
        t = re.sub(muster, " ", t, flags=re.I)

    if schaden_hinweis:
        t += " " + schaden_hinweis.lower()

    for stufe in (TOTALSCHADEN, UNFALL, BASTLER):
        treffer = sorted({m.group(0).strip() for muster in STICHWOERTER[stufe]
                          for m in re.finditer(muster, t, flags=re.I)})
        if treffer:
            return stufe, "Stichwörter: " + ", ".join(treffer)

    if clean_title:
        return UNFALLFREI, "Seite meldet Clean Title (Carfax)"
    return GEBRAUCHT, "keine Schadenshinweise gefunden"
