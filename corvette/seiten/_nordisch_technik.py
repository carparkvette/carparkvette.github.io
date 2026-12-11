"""Gemeinsame Technik von Blocket.se, Finn.no und DBA.dk (gleicher Betreiber "Vend").

Die Suchseite /mobility/search/car?q=corvette enthält die Ergebnisse als
Base64-verpackten Datenblock ("data-react-query-state").
Kilometer: Schweden gibt "Mil" an (1 schwedische Meile = 10 km).
"""
import base64
import json
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, SeitenFehler, abrufen

EINHEIT_KM = {"SCANDINAVIAN_MILE": 10, "KILOMETER": 1, "MILE": 1.609344}


def suchen(basis: str, kuerzel: str, land: str, melde=print):
    funde, gelesen, gesamt = {}, 0, None
    for seite in range(1, 60):
        url = f"{basis}/mobility/search/car?" + urllib.parse.urlencode({"q": profile.F("modell"), "page": seite})
        daten = _ergebnisse(abrufen(url))
        gesamt = ((daten.get("metadata") or {}).get("result_size") or {}).get("match_count", 0)
        docs = daten.get("docs") or []
        gelesen += len(docs)
        for d in docs:
            fz = _umwandeln(d, kuerzel, land)
            if fz:
                funde[fz.schluessel] = fz
        letzte = ((daten.get("metadata") or {}).get("paging") or {}).get("last", 1)
        if not docs or seite >= letzte:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        # zu viele Treffer (allgemeines Suchwort): Gefundenes behalten, aber nichts als "offline" markieren
        raise Teilergebnis(f"{basis}: nur {gelesen} von {gesamt} gelesen", list(funde.values()))
    return list(funde.values())


def _ergebnisse(html: str) -> dict:
    m = re.search(r'<script type="application/json" data-react-query-state[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise SeitenFehler("Datenblock nicht gefunden – Seite umgebaut?")
    zustand = json.loads(base64.b64decode(m.group(1).strip()))
    for q in zustand.get("queries", []):
        daten = (q.get("state") or {}).get("data")
        if isinstance(daten, dict) and "docs" in daten:
            return daten
    raise SeitenFehler("Keine Suchergebnisse im Datenblock")


def _umwandeln(d: dict, kuerzel: str, land: str):
    preis = d.get("price") or {}
    km = d.get("mileage")
    if km is not None:
        km = round(km * EINHEIT_KM.get(d.get("mileage_unit"), 1))
    koord = d.get("coordinates") or {}
    titel = " ".join(x for x in (d.get("heading"), d.get("model_specification")) if x)
    return fahrzeug_bauen(
        quelle=kuerzel, quell_id=d.get("id") or d.get("ad_id"), titel=titel,
        link=d.get("canonical_url") or "", land_code=land, preis=preis.get("amount"),
        waehrung=preis.get("currency_code") or "EUR", km=km, ort=d.get("location") or "",
        erstzulassung=str(d.get("year") or ""), modell=f"{d.get('make', '')} {d.get('model', '')}",
        fotos=d.get("image_urls") or ([d["image"]["url"]] if d.get("image") else []),
        verkaeufer=d.get("organisation_name") or ("Privat" if d.get("dealer_segment") == "Privat" else ""),
        lat=koord.get("lat"), lon=koord.get("lon"), getriebe=d.get("transmission") or "",
        online_seit=d.get("timestamp"),
    )
