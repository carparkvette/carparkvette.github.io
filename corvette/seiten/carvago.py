"""Seiten-Modul für Carvago (carvago.com, Tschechien – Händlerautos aus ganz Europa, Lieferung nach Hause).

Die Suchseite /cars/<marke>/<modell>?page=N enthält die Ergebnisse im Next.js-Datenblock
(pageProps.searchResults, 20 Autos pro Seite). Kennt Carvago das Modell nicht, kommen alle Autos der
Marke – die Erkennung sortiert dann aus.
"""
from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, abrufen, json_aus_skript

NAME = "Carvago"
KUERZEL = "carvago"
FREITEXT = True   # bei BMW: je eine Suche für 535 und 540
BASIS = "https://carvago.com"
MAX_SEITEN = 60

LAND = {"GERMANY": "DE", "BELGIUM": "BE", "NETHERLANDS": "NL", "FRANCE": "FR", "ITALY": "IT", "SPAIN": "ES", "AUSTRIA": "AT",
        "CZECH_REPUBLIC": "CZ", "CZECHIA": "CZ", "POLAND": "PL", "SLOVAKIA": "SK", "DENMARK": "DK", "SWEDEN": "SE", "LUXEMBOURG": "LU",
        "HUNGARY": "HU", "SLOVENIA": "SI", "CROATIA": "HR", "PORTUGAL": "PT", "ROMANIA": "RO", "SWITZERLAND": "CH", "FINLAND": "FI"}


def suchen(melde=print):
    pfad = f"{BASIS}/cars/{profile.F('marke')}/{profile.F('modell')}".rstrip("/")
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, MAX_SEITEN + 1):
        sr = json_aus_skript(abrufen(f"{pfad}?page={seite}" if seite > 1 else pfad))["props"]["pageProps"]["searchResults"]
        gesamt = sr.get("total") or 0
        items = sr.get("items") or []
        gelesen += len(items)
        for a in items:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        if not items or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    if gesamt > gelesen * 1.1:
        raise Teilergebnis(f"Carvago: nur {gelesen} von {gesamt} gelesen", list(funde.values()))
    return list(funde.values())


def _umwandeln(a: dict):
    if not a.get("id") or a.get("status") not in (None, "active"):
        return None
    preis = (a.get("price_information") or {})
    betrag = ((preis.get("nice_price_data") or {}).get("price"))
    land = LAND.get((a.get("location_country") or "").replace("COUNTRY_", ""), "EU")
    merkmale = " ".join(a.get("catalog_features") or [])
    karosserie = "Kombi" if "CARSTYLE_STATION_WAGON" in merkmale or "CARSTYLE_ESTATE" in merkmale else \
        "Cabrio" if "CARSTYLE_CABRIO" in merkmale or "CARSTYLE_CONVERTIBLE" in merkmale else ""
    kraftstoff = "Diesel" if "FUELTYPE_DIESEL" in merkmale else "Benzin" if "FUELTYPE_PETROL" in merkmale else ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=f"{a.get('title') or ''} {karosserie}".strip(),
        link=f"{BASIS}/de/auto/{a['id']}/{a.get('slug') or ''}", land_code=land, preis=betrag,
        waehrung=preis.get("currency") or "EUR", km=a.get("mileage"), erstzulassung=(a.get("registration_date") or "")[:7].replace("-", "/"),
        modell=f"{a.get('make') or ''} {a.get('model') or ''}", fotos=(a.get("images") or [])[:12],
        verkaeufer="Händler (über Carvago)", ps=a.get("power_hp"), beschreibung=f"{kraftstoff} {karosserie}",
        getriebe="Automatik" if "TRANSMISSION_AUTOMATIC" in merkmale else "Schaltgetriebe" if "TRANSMISSION_MANUAL" in merkmale else "",
    )
