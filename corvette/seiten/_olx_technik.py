"""Gemeinsame Technik von OLX.ro (Rumänien) und OLX.bg (Bulgarien).

Die Suchseite enthält alle Anzeigen im Datenblock window.__PRERENDERED_STATE__.
(Die OLX-Datenschnittstelle /api/v1/offers ist für Programme gesperrt – wir nutzen
nur die normale Webseite.) Die Seiten antworten oft langsam.
"""
import html as html_lib
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

# Schlüssel für den Kilometerstand je Land
KM_SCHLUESSEL = ("rulaj_pana", "probeg", "mileage", "milage")


def suchen(such_adresse: str, kuerzel: str, land: str, melde=print):
    funde, gelesen, gesamt = {}, 0, None
    for seite in range(1, 26):
        trenner = "&" if "?" in such_adresse else "?"
        html = abrufen(such_adresse + (f"{trenner}page={seite}" if seite > 1 else ""), zeitlimit=180)
        liste = _liste(html)
        gesamt = liste.get("totalElements", 0)
        anzeigen = liste.get("ads") or []
        gelesen += len(anzeigen)
        for a in anzeigen:
            fz = _umwandeln(a, kuerzel, land)
            if fz:
                funde[fz.schluessel] = fz
        if not anzeigen or seite >= (liste.get("totalPages") or 1):
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"{kuerzel}: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _liste(html: str) -> dict:
    m = re.search(r'window\.__PRERENDERED_STATE__\s*=\s*("(?:[^"\\]|\\.)*")', html, re.S)
    if not m:
        raise SeitenFehler("OLX: Datenblock nicht gefunden – Seite umgebaut oder gesperrt?")
    return (json.loads(json.loads(m.group(1))).get("listing") or {}).get("listing") or {}


def _umwandeln(a: dict, kuerzel: str, land: str):
    p = {x.get("key"): x.get("normalizedValue") or x.get("value") for x in a.get("params") or []}
    preis = (a.get("price") or {}).get("regularPrice") or {}
    karte = a.get("map") or {}
    ort = a.get("location") or {}
    km = next((p[k] for k in KM_SCHLUESSEL if p.get(k)), None)
    if km is None and str(p.get("motor_mileage_thou") or "").isdigit():   # OLX.ua: Tausend km
        km = str(int(p["motor_mileage_thou"]) * 1000)
    beschreibung = html_lib.unescape(re.sub(r"<[^>]+>", " ", a.get("description") or ""))
    zustand = (p.get("state") or "").lower()
    return fahrzeug_bauen(
        quelle=kuerzel, quell_id=a["id"], titel=a.get("title") or "", link=a.get("url") or "",
        land_code=land, preis=preis.get("value"), waehrung=preis.get("currencyCode") or "EUR",
        km=int(km) if km and str(km).isdigit() else None,
        ort=", ".join(x for x in (ort.get("cityName"), ort.get("regionName")) if x),
        erstzulassung=str(p.get("year") or p.get("motor_year") or ""), modell="" if land == "UA" else f"{profile.F('Marke')} {p.get('model') or ''}",   # UA: Modell oft falsch gewählt
        beschreibung=("Import aus den USA · " if p.get("car_from") == "usa" else "") +
                     ("noch nicht verzollt · " if p.get("cleared_customs") in ("no", "in_future") else "") + beschreibung, fotos=[f.split(";")[0] + ";s=1280x960" for f in a.get("photos") or []],
        verkaeufer=(a.get("user") or {}).get("company_name") or ("Händler" if a.get("isBusiness") else "Privat"),
        vin=p.get("vin") or "", lat=karte.get("lat"), lon=karte.get("lon"),
        ps=int(p["engine_power"]) if str(p.get("engine_power") or "").isdigit() else None,
        hubraum=(round(int(p["enginesize"]) / 1000, 1) if str(p.get("enginesize") or "").isdigit()
                 else float(p["motor_engine_size_litre"]) if re.fullmatch(r"\d+(?:\.\d)?", str(p.get("motor_engine_size_litre") or "")) else None),
        art="Verhandlungsbasis" if preis.get("negotiable") else "Festpreis",
        online_seit=a.get("createdTime"),
        schaden="beschädigt (laut Anzeige)" if zustand in ("damaged", "avariat", "accidentat", "ударен") else "",
    )
