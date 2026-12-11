"""Seiten-Modul für Bytbil.com (Schweden) – Händler-Autobörse (gehört wie Blocket zu Schibsted).

Jedes Inserat ist ein <div … data-model-id="…"> mit Titel-Link, Zeile
"Jahr | x mil | Ort" (1 schwedische Meile = 10 km) und Preis in Kronen.
Weitere Seiten über &Page=N (24 pro Seite).
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "Bytbil"
KUERZEL = "bytbil"
FREITEXT = True   # bei BMW: je eine Suche für 535 und 540
def _basis():
    return f"https://www.bytbil.com/bil?Makes={profile.F('Marke')}&Models={profile.F('Modell')}"


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def suchen(melde=print):
    funde = {}
    for seite in range(1, 20):
        code = abrufen(_basis() + (f"&Page={seite}" if seite > 1 else ""))
        teile = re.split(r'data-model-id="', code)[1:]
        neu = 0
        for teil in teile:
            fz_id = re.match(r"(\d+)", teil)
            if fz_id and fz_id.group(1) not in funde:
                funde[fz_id.group(1)] = _umwandeln(fz_id.group(1), teil.split('class="result-list-item')[0])
                neu += 1
        if not neu or f"Page={seite + 1}&" not in code.replace("&amp;", "&"):
            break
    melde(f"  {len(funde)} Anzeigen gelesen")
    return [fz for fz in funde.values() if fz]


def _umwandeln(fz_id: str, teil: str):
    link = re.search(r'<a[^>]*href="(/[^"]+)"[^>]*>(.*?)</a>', teil, re.S)
    zeile = re.search(r'<p class="uk-text-truncate">(.*?)</p>', teil, re.S)
    felder = [x.strip() for x in _text(zeile.group(1)).split("|")] if zeile else []
    jahr = next((f for f in felder if re.fullmatch(r"(19|20)\d\d", f)), "")
    km = None
    mil = next((f for f in felder if f.endswith(" mil")), "")
    if mil:
        ziffern = re.sub(r"[^\d]", "", mil)
        km = int(ziffern) * 10 if ziffern else None
    ort = felder[-1] if felder and felder[-1] not in (jahr, mil) else ""
    preis = re.search(r'class="car-price-main">(.*?)</span>', teil, re.S)
    preis = re.sub(r"[^\d]", "", _text(preis.group(1))) if preis else ""
    foto = re.search(r"background-image: url\((https://[^)]+)\)", teil)
    titel = _text(link.group(2)) if link else profile.F("voll")
    if "köpes" in re.sub(r"\s", "", titel).lower():
        return None  # "KÖPES" = Kaufgesuch, kein Angebot
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=fz_id, titel=titel,
        link="https://www.bytbil.com" + link.group(1) if link else _basis(), land_code="SE",
        preis=int(preis) if preis else None, waehrung="SEK", km=km, ort=ort,
        erstzulassung=jahr, modell=profile.F("voll"),
        fotos=[foto.group(1)] if foto else [],
        verkaeufer="Händler",
    )
