"""Seiten-Modul für TrueCar (USA – sehr große Händlerbörse).

TrueCar zeigt nach vielen schnellen Abrufen eine Sperre. Darum: nur EINMAL AM TAG (siehe main.py),
nur die erste Seite je Generation (/listings/<marke>/<modell>/year-<von>-<bis>/), lange Pausen.
Kommt trotzdem eine Bot-Prüfung, hört das Modul für heute auf – es wird nichts umgangen.
"""
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen, abrufen, bot_pruefung, json_aus_skript

NAME = "TrueCar (USA, 1× täglich)"
KUERZEL = "truecar"
EINMAL_AM_TAG = True
BASIS = "https://www.truecar.com"


def suchen(melde=print):
    funde = {}
    for n, p in enumerate(profile.aktive()):
        von, bis = min(p.modelljahre), max(p.modelljahre)
        url = f"{BASIS}/used-cars-for-sale/listings/{profile.F('marke')}/{profile.F('modell')}/year-{von}-{bis}/"
        try:
            h = abrufen(url, pause=20.0 if n else 0, versuche=1)
        except SeitenFehler as f:
            if not funde:
                raise Uebersprungen(f"heute gesperrt ({f}) – morgen wieder") from f
            raise Teilergebnis("Sperre nach einigen Abrufen – Rest morgen", list(funde.values())) from f
        if bot_pruefung(h):
            if not funde:
                raise Uebersprungen("Bot-Prüfung – heute nicht weiter")
            raise Teilergebnis("Bot-Prüfung – Rest morgen", list(funde.values()))
        ap = json_aus_skript(h)["props"]["pageProps"].get("__APOLLO_STATE__") or {}
        for k, v in ap.items():
            if k.startswith("ConsumerSummaryListing"):
                fz = _umwandeln(v, ap, h)
                if fz:
                    funde[fz.schluessel] = fz
    melde(f"  {len(funde)} passende Autos (nur erste Seite je Generation)")
    # Nur die erste Seite: nichts als "nicht mehr online" markieren
    raise Teilergebnis("nur die erste Seite je Generation", list(funde.values()))


def _umwandeln(v: dict, ap: dict, h: str):
    fz = v.get("vehicle") or {}
    d = fz.get("details") or {}
    vin = fz.get("vin") or d.get("vin") or ""
    if not vin:
        return None
    preis = (v.get("pricing") or {}).get("listPrice")
    haendler = ap.get(((v.get("dealership") or {}).get("__ref")) or "", {})
    bilder = [((e.get("node") or {}).get("url")) for x, g in v.items() if x.startswith("galleryImages")
              for e in (g or {}).get("edges") or []]
    link = re.search(rf'href="(/used-cars-for-sale/listing/{vin}/[^"?]*)', h)
    stil = fz.get("style") or {}
    titel = f"{fz.get('year', '')} {(fz.get('make') or {}).get('name', '')} {(fz.get('model') or {}).get('name', '')} {stil.get('trimName') or ''} {stil.get('name') or ''}"
    hist = v.get("conditionHistory") or {}
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=vin, titel=re.sub(r"\s+", " ", titel).strip(),
        link=BASIS + (link.group(1) if link else f"/used-cars-for-sale/listing/{vin}/"), land_code="US",
        preis=preis, waehrung="USD", meilen=fz.get("mileage"), modelljahr=fz.get("year"), vin=vin,
        modell=f"{(fz.get('make') or {}).get('name', '')} {(fz.get('model') or {}).get('name', '')}",
        farbe=fz.get("exteriorColor") or "", getriebe={"Automatic": "Automatik", "Manual": "Schaltgetriebe"}.get(fz.get("transmission"), ""),
        fotos=[b for b in bilder if b], verkaeufer=haendler.get("name") or "Händler",
        ort=", ".join(x for x in (d.get("dealerCity"), d.get("dealerState")) if x),
        beschreibung=f"{fz.get('engine') or ''} · Unfälle laut Historie: {hist.get('accidentCount', '–')} · "
                     f"Vorbesitzer: {hist.get('ownerCount', '–')} · {'Clean Title' if hist.get('isCleanTitle') else ''}",
        clean_title=hist.get("isCleanTitle"),
    )
