"""Seiten-Modul für Hasznaltauto.hu (Ungarn).

Suche: /szemelyauto/chevrolet/corvette (weitere Seiten: /page2, /page3 ...).
Jede Anzeigenkarte enthält Baujahr ("1999/4"), km, Leistung, Zustand, Preis (Ft), Ort.
Die Adresse der Anzeige enthält oft die genaue Modellbezeichnung ("..._c5_targa-123").

Hinweis: Die Seite sperrt manchmal automatische Abrufe (Fehler 403). Dann wird sie
bei diesem Lauf übersprungen – die Sperre wird bewusst NICHT umgangen.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, abrufen, zahl_aus_text

NAME = "Hasznaltauto.hu"
KUERZEL = "hasznaltauto"
BASIS = "https://www.hasznaltauto.hu"
# Zustandsangaben der Seite, die einen Schaden bedeuten
SCHADEN = {"sérült": "beschädigt (laut Anzeige)", "motorhibás": "Motorschaden (laut Anzeige)",
           "hiányos": "unvollständig (laut Anzeige)", "hibás": "defekt (laut Anzeige)",
           "totálkáros": "Totalschaden (laut Anzeige)"}


def suchen(melde=print):
    funde, gelesen, gesamt = {}, 0, None
    for seite in range(1, 40):
        try:
            html = abrufen(BASIS + f"/szemelyauto/{profile.F('marke')}/{profile.F('modell')}" + (f"/page{seite}" if seite > 1 else ""))
        except SeitenFehler as f:
            if seite == 1:
                raise
            raise Teilergebnis(f"Seite {seite} gesperrt, {gelesen} von {gesamt} gelesen",
                               list(funde.values())) from f
        if gesamt is None:
            m = re.search(r"(\d[\d\s.]*)\s*találat", re.sub(r"<[^>]+>", " ", html))
            gesamt = int(re.sub(r"\D", "", m.group(1))) if m else 0
        karten = _karten(html)
        if not karten:
            break
        gelesen += len(karten)
        for k in karten:
            fz = fahrzeug_bauen(quelle=KUERZEL, land_code="HU", waehrung="HUF", **k)
            if fz:
                funde[fz.schluessel] = fz
        if gesamt and gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt or '?'} Corvette-Anzeigen gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"Hasznaltauto: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _text(s: str) -> str:
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _badge(block: str, name: str) -> str:
    m = re.search(rf'data-testid="listing-card-highlighted-info-badge-{name}".*?'
                  r'class="highlighted-info__text[^"]*">(.*?)</span>', block, re.S)
    return _text(m.group(1)) if m else ""


def _karten(html: str) -> list[dict]:
    ergebnis = []
    for block in html.split('data-testid="listing-card"')[1:]:
        link = re.search(r'href="(/szemelyauto/[^"]+-(\d+))"', block)
        if not link:
            continue
        pfad, adid = link.group(1), link.group(2)
        titel = _text((re.search(r'<h2[^>]*listing-card__title[^>]*>(.*?)</h2>', block, re.S) or [None, ""])[1])
        slug = pfad.rsplit("/", 1)[-1].rsplit("-", 1)[0].replace("_", " ")
        ort = _text((re.search(r'data-testid="listing-card-location".*?<div class="d-flex align-items-center">\s*([^<(]+)',
                               block, re.S) or [None, ""])[1])
        preis = _text((re.search(r'data-testid="listing-card-price">(.*?)</div>', block, re.S) or [None, ""])[1])
        bild = re.search(r'src="(https://img\.hasznaltautocdn\.com/)\d+x\d+(/[^"]+)"', block)
        zustand = _badge(block, "condition").lower()
        verk = "Privat" if "Magánszemély" in block else "Händler"
        ergebnis.append(dict(
            quell_id=adid, titel=titel if slug.lower() in titel.lower() else f"{titel} ({slug})",
            link=BASIS + pfad, ort=ort, erstzulassung=_badge(block, "manufacture-date").replace("/", "/"),
            km=zahl_aus_text(_badge(block, "mileage").replace(" ", "")),
            preis=zahl_aus_text(preis.replace(" ", "")) if re.search(r"\d", preis) else None,
            ps=zahl_aus_text((re.search(r"(\d+)\s*LE", _badge(block, "engine-power")) or [None, None])[1]),
            fotos=[bild.group(1) + "704x528" + bild.group(2)] if bild else [],
            verkaeufer=verk, schaden=SCHADEN.get(zustand, ""),
        ))
    return ergebnis
