"""Seiten-Modul für MarketCheck (USA) – offizielle Schnittstelle mit Inseraten fast aller US-Händler
(auch das, was auf Cars.com, Autotrader, CarGurus usw. steht).

Gratis-Paket: 500 Abrufe im Monat. Darum:
  * nur EINMAL AM TAG je Modell (siehe main.py)
  * nur Inserate, die MarketCheck in den letzten 2 Tagen NEU gesehen hat (first_seen_days=0-1)
  * höchstens MAX_SEITEN Abrufe je Modell und Tag, höchstens MONATS_GRENZE im Monat (Zähler in der Datenbank)
Weil nur neue Inserate kommen, markiert ein Lauf nichts als "nicht mehr online" (NUR_NEUE). Autos, die
MarketCheck 45 Tage lang nicht mehr neu meldet, gelten als weg (siehe datenbank.oeffnen).

Der Schlüssel steht nur als GitHub-Geheimnis MARKETCHECK_API_KEY bereit – er kommt nie ins Protokoll
(Fehlermeldungen werden ohne Adresse ausgegeben, Bild-Adressen ohne Schlüssel angefordert).
"""
import json
import os
import sqlite3
import urllib.parse
from datetime import datetime

from .. import profile
from ..einstellungen import DATENBANK_DATEI
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen, abrufen

NAME = "MarketCheck (US-Händler, 1× täglich)"
KUERZEL = "marketcheck"
EINMAL_AM_TAG = True
NUR_NEUE = True
ADRESSE = "https://api.marketcheck.com/v2/search/car/active"
MONATS_GRENZE = 450          # Gratis-Paket: 500 – etwas Luft lassen
SEITE = 50                   # mehr erlaubt die Schnittstelle nicht

# je Fahrzeugfamilie: Suchwerte und höchstens so viele Abrufe am Tag
SUCHE = {
    "corvette": ({"make": "Chevrolet", "model": "Corvette", "year_range": "1997-2019"}, 2),
    "mustang": ({"make": "Ford", "model": "Mustang", "year_range": "2011-2023"}, 3),
    "bmw5": ({"make": "BMW", "model": "5 Series", "year_range": "2010-2023"}, 2),
    "audis4": ({"make": "Audi", "model": "S4", "year_range": "1997-2025"}, 1),
    "audis5": ({"make": "Audi", "model": "S5", "year_range": "2007-2025"}, 1),
    "audis6": ({"make": "Audi", "model": "S6", "year_range": "2012-2018"}, 1),
    "audis7": ({"make": "Audi", "model": "S7", "year_range": "2012-2018"}, 1),
}


def _zaehler(mehr: int = 0) -> int:
    """Abrufe in diesem Monat (in der Datenbank, damit es über alle Cloud-Läufe zählt)."""
    monat = datetime.now().strftime("%Y-%m")
    db = sqlite3.connect(DATENBANK_DATEI, timeout=30)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS marketcheck_abrufe (monat TEXT PRIMARY KEY, anzahl INTEGER)")
        if mehr:
            db.execute("INSERT INTO marketcheck_abrufe VALUES (?, ?) ON CONFLICT(monat) DO UPDATE SET anzahl = anzahl + ?",
                       (monat, mehr, mehr))
            db.commit()
        z = db.execute("SELECT anzahl FROM marketcheck_abrufe WHERE monat=?", (monat,)).fetchone()
        return z[0] if z else 0
    finally:
        db.close()


def _laden(schluessel: str, werte: dict, start: int) -> dict:
    param = {"api_key": schluessel, "car_type": "used", "first_seen_days": "0-1", "sort_by": "first_seen",
             "sort_order": "desc", "rows": SEITE, "start": start, "append_api_key": "false", **werte}
    _zaehler(1)
    try:
        return json.loads(abrufen(ADRESSE + "?" + urllib.parse.urlencode(param), versuche=1, zeitlimit=40, pause=3,
                                  kopfzeilen={"Accept": "application/json"}))
    except SeitenFehler as f:
        # die Adresse enthält den Schlüssel -> nur den Fehlergrund weitergeben
        raise SeitenFehler("MarketCheck: " + str(f).rsplit(":", 1)[-1].strip()) from None


def _umwandeln(l: dict):
    b, d, m = l.get("build") or {}, l.get("dealer") or {}, l.get("media") or {}
    ort = ", ".join(x for x in (d.get("city"), d.get("state")) if x)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=l.get("vin") or l.get("id"), titel=l.get("heading") or
        f"{b.get('year', '')} {b.get('make', '')} {b.get('model', '')} {b.get('trim', '')}",
        link=l.get("vdp_url") or "", land_code="US", preis=l.get("price"), waehrung="USD",
        meilen=l.get("miles"), modelljahr=b.get("year"), modell=f"{b.get('model', '')} {b.get('trim', '')}".strip(),
        ort=ort, fotos=(m.get("photo_links") or [])[:20], vin=l.get("vin") or "",
        farbe=l.get("exterior_color") or "", getriebe=b.get("transmission") or "",
        verkaeufer="Privat" if l.get("seller_type") == "fsbo" else "Händler",
        online_seit=l.get("first_seen_at_date") or None)


def suchen(melde=print):
    schluessel = os.environ.get("MARKETCHECK_API_KEY", "").strip()
    if not schluessel:
        raise Uebersprungen("kein MarketCheck-Schlüssel (GitHub-Geheimnis MARKETCHECK_API_KEY)")
    eintrag = next((v for k, v in SUCHE.items() if (profile.FAMILIE or "corvette") == k), None)
    if not eintrag:
        raise Uebersprungen("Modell nicht eingerichtet")
    werte, max_seiten = eintrag
    funde, gelesen, gesamt = {}, 0, 0
    for n in range(max_seiten):
        if _zaehler() >= MONATS_GRENZE:
            melde(f"  Monatsgrenze ({MONATS_GRENZE} Abrufe) erreicht – weiter im nächsten Monat")
            break
        try:
            d = _laden(schluessel, werte, n * SEITE)
        except SeitenFehler as f:
            if not funde:
                raise Uebersprungen(str(f)) from None
            raise Teilergebnis(str(f), list(funde.values())) from None
        liste = d.get("listings") or []
        gesamt = d.get("num_found") or 0
        gelesen += len(liste)
        for l in liste:
            fz = _umwandeln(l)
            if fz:
                funde[fz.schluessel] = fz
        if (n + 1) * SEITE >= gesamt or not liste:
            break
    melde(f"  {gelesen} von {gesamt} neuen Inseraten gelesen, {len(funde)} passend · {_zaehler()} Abrufe diesen Monat")
    return list(funde.values())
