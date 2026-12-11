"""Seiten-Modul für Kleinanzeigen.de (Deutschland, viele Privatverkäufer).

Gesucht wird "corvette" in der Kategorie Autos mit Erstzulassung ab 1997.
Eine zweite Suche mit dem Filter "beschädigtes Fahrzeug" markiert Unfallwagen.
Die Ergebnisliste enthält Titel, Beschreibungsanfang, Preis, km, EZ, PLZ/Ort und ein Foto.
"""
import html as html_lib
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, zahl_aus_text

NAME = "Kleinanzeigen"
KUERZEL = "kleinanzeigen"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i
BASIS = "https://www.kleinanzeigen.de"
MAX_SEITEN = 50

def _suche(schaden=False):
    ez = min(p.such_jahre[0] for p in profile.aktive())
    return "/s-autos/{seite}" + profile.F("modell") + f"/k0c216+autos.ez_i:{ez}%2C" + ("+autos.schaden_s:ja" if schaden else "")


def suchen(melde=print):
    beschaedigt = {a["id"] for a in _alle_anzeigen(_suche(True))}
    anzeigen = _alle_anzeigen(_suche())
    melde(f"  {len(anzeigen)} Anzeigen ab EZ 1997 gelesen ({len(beschaedigt)} als beschädigt markiert)")
    funde = []
    for a in anzeigen:
        fz = _umwandeln(a, a["id"] in beschaedigt)
        if fz:
            funde.append(fz)
    return funde


def _alle_anzeigen(muster: str) -> list[dict]:
    gesehen, ergebnis = set(), []
    for nr in range(1, MAX_SEITEN + 1):
        html = abrufen(BASIS + muster.format(seite=f"seite:{nr}/" if nr > 1 else ""))
        neue = [a for a in _anzeigen_lesen(html) if a["id"] not in gesehen]
        if nr == 1 and "srchrslt-adtable" not in html and "Es wurden leider keine" not in html:
            raise SeitenFehler("Kleinanzeigen: Ergebnisliste nicht gefunden – Seite umgebaut oder gesperrt?")
        if not neue:
            break  # letzte Seite erreicht (die Seite springt dann wieder auf Seite 1)
        for a in neue:
            gesehen.add(a["id"])
            ergebnis.append(a)
        if f"seite:{nr + 1}" not in html:
            break
    return ergebnis


def _anzeigen_lesen(html: str) -> list[dict]:
    anzeigen = []
    for kopf, inhalt in re.findall(r'(<article[^>]*data-adid="\d+"[^>]*>)(.*?)</article>', html, re.S):
        adid = re.search(r'data-adid="(\d+)"', kopf).group(1)
        pfad = (re.search(r'data-href="([^"]+)"', kopf) or [None, ""])[1]
        info = {}
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', inhalt, re.S)
        if m:
            try:
                info = json.loads(m.group(1))
            except ValueError:
                pass
        ohne = re.sub(r"<script.*?</script>|<svg.*?</svg>", " ", inhalt, flags=re.S)
        text = html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", ohne)))
        teile = [t.strip() for t in text.split("|") if t.strip()]
        ort = next((t for t in teile if re.match(r"^\d{5}\s", t)), "")
        preis_text = next((t for t in teile if re.search(r"€|^VB$|verschenken", t)), "")
        anzeigen.append({
            "id": adid, "pfad": pfad,
            "titel": info.get("title") or next((t for t in teile if "orvette" in t.lower()), ""),
            "beschreibung": info.get("description") or "",
            "foto": info.get("contentUrl") or "",
            "plz": ort[:5], "ort": ort[6:].strip(),
            "preis": zahl_aus_text(preis_text.replace("€", "")) if "€" in preis_text else None,
            "vb": "VB" in preis_text,
            "km": zahl_aus_text(next((t for t in teile if re.fullmatch(r"[\d.]+ km", t)), None)),
            "ez": (re.search(r"EZ (\d\d/\d{4})", text) or [None, ""])[1],
        })
    return anzeigen


def _umwandeln(a: dict, beschaedigt: bool):
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=a["titel"], link=BASIS + a["pfad"],
        land_code="DE", preis=a["preis"], waehrung="EUR", km=a["km"], ort=a["ort"],
        plz=a["plz"], erstzulassung=a["ez"], beschreibung=a["beschreibung"],
        fotos=[a["foto"]] if a["foto"] else [], art="Verhandlungsbasis" if a["vb"] else "Festpreis",
        schaden="beschädigt (laut Anzeige)" if beschaedigt else "",
    )
