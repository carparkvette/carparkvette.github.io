"""Seiten-Modul für TipCars.com (Tschechien – große Händlerbörse).

Die Modellseite /<marke>-<modell>/?str=<seite>-20 zeigt 20 Anzeigen; jede Karte trägt einen
Datenblock (data-measure-data-value) mit Baujahr, km, kW, Hubraum und Preis. robots.txt erlaubt das.
"""
import html as html_lib
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "TipCars (CZ)"
KUERZEL = "tipcars"
BASIS = "https://www.tipcars.com"


def _karten(h: str) -> list:
    marken = [m for m in re.finditer(r'data-measure-data-value="(\[[^"]*made_year[^"]*)"', h)]
    karten = []
    for n, m in enumerate(marken):
        ende = marken[n + 1].start() if n + 1 < len(marken) else m.end() + 8000
        try:
            daten = json.loads(html_lib.unescape(m.group(1)))[1]
        except (ValueError, IndexError):
            continue
        karten.append((daten, h[m.end():ende]))
    return karten


def suchen(melde=print):
    pfad = f"{BASIS}/{profile.F('marke')}-{profile.F('modell')}/"
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 60):
        try:
            h = abrufen(pfad + (f"?str={seite}-20" if seite > 1 else ""))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        if seite == 1:
            g = re.search(r"(\d[\d\s]*)\s*(?:inzerát|vozid|nabíd)", re.sub(r"<[^>]+>", " ", h))
            gesamt = int(re.sub(r"\D", "", g.group(1))) if g else 0
        karten = _karten(h)
        for daten, k in karten:
            fz = _umwandeln(daten, k)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(karten)
        if len(karten) < 20 or (gesamt and gelesen >= gesamt):
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(d: dict, k: str):
    link = re.search(r'data-offer-listing-url-param="([^"]+)"', k)
    alt = re.search(r'alt="([^"]+?)(?: - fotografie inzerátu)?"', k)
    bild = re.search(r'<img[^>]+src="(https://g\.tipcars\.com/[^"]+)"', k)
    titel = html_lib.unescape(alt.group(1)) if alt else ""
    if not d.get("id") or not titel:
        return None
    if d.get("price_currency") not in (None, "A"):   # A = Kč; andere Währungen sind selten
        return None
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=d["id"], titel=titel, link=BASIS + (link.group(1) if link else ""), land_code="CZ",
        preis=d.get("price"), waehrung="CZK", km=d.get("odometer") if d.get("odometer_unit") in (None, "A") else None,
        erstzulassung=str(d.get("made_year") or ""), modell=titel,
        ps=round(d["engine_power"] * 1.36) if d.get("engine_power") and d.get("engine_power_unit") == "A" else None,
        hubraum=round(d["engine_capacity"] / 1000, 1) if d.get("engine_capacity") else None,
        fotos=[html_lib.unescape(bild.group(1))] if bild else [], verkaeufer="Händler",
    )
