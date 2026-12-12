"""Seiten-Modul für CARS.BG (Bulgarien – größte Autobörse des Landes).

/carslist.php?brandId=<Marke>&models[]=<Modell>&page=N liefert fertige HTML-Karten (Link /offer/<id>).
Marken-/Modellnummern stehen fest in MODELLE (aus dem Suchformular von cars.bg).
"""
import html as htmlmod
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, Uebersprungen, abrufen

NAME = "CARS.BG (Bulgarien)"
KUERZEL = "carsbg"
BASIS = "https://www.cars.bg"
MAX_SEITEN = 40
MODELLE = {"corvette": (15, [1578]), "mustang": (26, [463]), "audis6": (8, [92]), "audis4": (8, [90]),
           "audis5": (8, [91]), "bmw5": (10, [129, 130])}


def _text(x: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def suchen(melde=print):
    if profile.FAMILIE not in MODELLE:
        raise Uebersprungen("Modell bei cars.bg nicht eingerichtet")
    marke, modelle = MODELLE[profile.FAMILIE]
    basis = f"{BASIS}/carslist.php?brandId={marke}" + "".join(f"&models[]={m}" for m in modelle)
    funde, gelesen, gesehen = {}, 0, set()
    for seite in range(1, MAX_SEITEN + 1):
        h = abrufen(basis + (f"&page={seite}" if seite > 1 else ""), pause=2.0 if seite > 1 else 0)
        karten = re.split(r'(?=<a href="https://www\.cars\.bg/offer/)', h)[1:]
        ids = set(re.findall(r'href="https://www\.cars\.bg/offer/([0-9a-f]+)"', h))
        if not ids - gesehen:
            break   # Seite bringt nichts Neues mehr
        gesehen |= ids
        for k in karten:
            fz = _umwandeln(k[:5000])
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(karten)
        if f"page={seite + 1}" not in h or not karten:
            break
    else:
        raise Teilergebnis(f"mehr als {MAX_SEITEN} Seiten", list(funde.values()))
    melde(f"  {gelesen} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(k: str):
    link = re.match(r'<a href="(https://www\.cars\.bg/offer/([0-9a-f]+))"', k)
    titel = re.search(r'headline5[^"]*">(.*?)</h5>', k, re.S)
    if not link or not titel:
        return None
    preis = re.search(r"<!--\s*([\d,.]+)\s*(EUR|BGN|лв)", k)
    daten = re.search(r'body1 black">(.*?)</div>', k, re.S)
    daten = _text(daten.group(1)) if daten else ""
    jahr = re.match(r"((?:19|20)\d\d)", daten)
    km = re.search(r"([\d\s]+)\s*км", daten)
    besch = re.search(r'body2">(.*?)</div>', k, re.S)
    bild = re.search(r'url\(&quot;(https://[^&]+)&quot;\)', k)
    haendler = re.search(r'<a href="https://www\.cars\.bg/company/[^"]+">(.*?)</a>', k, re.S)
    ort = _text(haendler.group(1)).rsplit(",", 1)[-1].strip() if haendler else ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=link.group(2), titel=_text(titel.group(1)), link=link.group(1), land_code="BG",
        preis=float(preis.group(1).replace(",", "")) if preis else None,
        waehrung="EUR" if preis and preis.group(2) == "EUR" else "BGN",
        modelljahr=int(jahr.group(1)) if jahr else None, km=int(re.sub(r"\D", "", km.group(1))) if km else None,
        modell=_text(titel.group(1)), fotos=[bild.group(1)] if bild else [], ort=ort,
        beschreibung=f"{daten} · {_text(besch.group(1)) if besch else ''}",
        verkaeufer=_text(haendler.group(1)).rsplit(",", 1)[0] if haendler else "Privat",
    )
