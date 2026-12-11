"""Seiten-Modul für Streetside Classics (USA – große Klassik-/Sportwagenhändler-Kette, 8 Standorte).

Der Marken-Filter der Seite wird erst per JavaScript angewendet, darum: /vehicles?page=N blättern
(36 Autos je Seite, schema.org-Car-Karten) und hier nach Marke/Modell filtern.
Nur für Corvette und Mustang (BMW/Audi führen die nicht).
"""
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, abrufen

NAME = "Streetside Classics (USA)"
KUERZEL = "streetside"
BASIS = "https://www.streetsideclassics.com"
MAX_SEITEN = 80


def suchen(melde=print):
    marke, modell = profile.F("Marke").lower(), profile.F("Modell").lower()
    funde, gelesen, letzte = {}, 0, 1
    seite = 1
    while seite <= min(letzte, MAX_SEITEN):
        h = re.sub(r"\s+", " ", abrufen(f"{BASIS}/vehicles?page={seite}", pause=2.0 if seite > 1 else 0))
        seiten = [int(x) for x in re.findall(r"page=(\d+)", h)]
        letzte = max(seiten + [letzte])
        karten = re.split(r'(?=<a class="inventory-item")', h)[1:]
        gelesen += len(karten)
        for k in karten:
            hersteller = re.search(r"itemprop='manufacturer'>([^<]+)<", k)
            mod = re.search(r"itemprop='model'>([^<]+)<", k)
            if hersteller and mod and hersteller.group(1).strip().lower() == marke and mod.group(1).strip().lower().startswith(modell):
                fz = _umwandeln(k)
                if fz:
                    funde[fz.schluessel] = fz
        if not karten:
            break
        seite += 1
    melde(f"  {gelesen} Autos gelesen ({seite - 1} Seiten)")
    if letzte > MAX_SEITEN:
        raise Teilergebnis(f"mehr als {MAX_SEITEN} Seiten", list(funde.values()))
    return list(funde.values())


def _umwandeln(k: str):
    link = re.search(r'href="(/vehicles/([^/"]+)/[^"]*)"', k)
    if not link:
        return None
    feld = lambda n: (m.group(1).strip() if (m := re.search(rf"itemprop='{n}'>([^<]*)<", k)) else "")
    zusatz = re.search(r"itemprop='model'>[^<]*</span> <span>([^<]*)</span>", k)
    preis = re.search(r"class='inventory-price'>\$([\d,]+)", k)
    bild = re.search(r"background-image: url\(([^)]+)\)", k)
    jahr = feld("productionDate")
    titel = f"{jahr} {feld('manufacturer')} {feld('model')} {zusatz.group(1) if zusatz else ''}".strip()
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=link.group(2), titel=titel, link=BASIS + link.group(1), land_code="US",
        preis=float(preis.group(1).replace(",", "")) if preis else None, waehrung="USD",
        modelljahr=int(jahr) if jahr.isdigit() else None, modell=f"{feld('manufacturer')} {feld('model')}",
        fotos=[bild.group(1)] if bild else [], beschreibung=feld("description"),
        verkaeufer="Streetside Classics (Händler)",
    )
