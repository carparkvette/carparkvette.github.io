"""Seiten-Modul für Cars.co.za (Südafrika – größte Autobörse des Landes, Rechtslenker-Markt).

/searchVehicle.php?make_model=<Marke>[<Modell>]&P=N enthält im Next.js-Datenblock
(initialState.searchCarReducer.searchResults) bis 20 Autos je Seite. robots.txt erlaubt das.
"""
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, json_aus_skript

NAME = "Cars.co.za (Südafrika)"
KUERZEL = "carscoza"
BASIS = "https://www.cars.co.za"


def suchen(melde=print):
    q = urllib.parse.quote(f"{profile.F('Marke')}[{profile.F('Modell')}]")
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(0, 30):
        h = abrufen(f"{BASIS}/searchVehicle.php?make_model={q}" + (f"&P={seite}" if seite else ""))
        e = (((json_aus_skript(h).get("props") or {}).get("initialState") or {}).get("searchCarReducer") or {}).get("searchResults") or {}
        gesamt = (e.get("meta") or {}).get("total") or 0
        autos = e.get("data") or []
        for a in autos:
            fz = _umwandeln(a, h)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(autos)
        if not autos or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Autos gelesen")
    return list(funde.values())


def _umwandeln(a: dict, h: str):
    x = a.get("attributes") or {}
    aid = a.get("id")
    if not aid or x.get("new_or_used") == "New":
        return None
    titel = x.get("title") or ""
    link = re.search(rf'href="(/for-sale/[^"?]*/{aid}/)', h)
    bild = x.get("image") or {}
    slug = re.sub(r"[^A-Za-z0-9]+", "-", titel).strip("-")
    km = re.sub(r"\D", "", str(x.get("mileage") or ""))
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=aid, titel=titel, link=BASIS + (link.group(1) if link else f"/for-sale/used/{slug}/{aid}/"),
        land_code="ZA", preis=x.get("price"), waehrung="ZAR", km=int(km) if km else None,
        erstzulassung=str(x.get("year") or ""), modell=f"{x.get('make', '')} {x.get('model', '')} {x.get('variant') or ''}",
        farbe=x.get("colour") or "", getriebe={"Automatic": "Automatik", "Manual": "Schaltgetriebe"}.get(x.get("transmission"), ""),
        hubraum=round(float(x["engine_capacity"]) / 1000, 1) if str(x.get("engine_capacity") or "").replace(".", "").isdigit() and float(x["engine_capacity"]) > 100 else None,
        ort=", ".join(v for v in (x.get("agent_locality"), x.get("province")) if v), verkaeufer=x.get("agent_name") or "Händler",
        fotos=[f"https://img-ik.cars.co.za/ik-seo/carsimages/tr:n-search_result400x300:f-auto/{bild['name']}/{slug}.jpg?v={bild.get('version', '')}"] if bild.get("name") else [],
        beschreibung="Südafrika (Rechtslenker-Land) · " + (x.get("description") or ""),
        lat=x.get("agent_coords_0_coord"), lon=x.get("agent_coords_1_coord"),
    )
