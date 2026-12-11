"""Seiten-Modul für Hagerty Marketplace (USA – Auktionen und Kleinanzeigen von Liebhabern).

/marketplace/search?make=<Marke>&model=<Modell>&page=N liefert 33 Fahrzeuge im Apollo-Datenblock:
AuctionVehicleSearchNode (Auktion, aktuelles Gebot) und ListingVehicleSearchNode (Festpreis).
robots.txt erlaubt die Suchseite.
"""
import json
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, json_aus_skript

NAME = "Hagerty Marketplace (USA)"
KUERZEL = "hagerty"
BASIS = "https://www.hagerty.com/marketplace"


def suchen(melde=print):
    q = urllib.parse.urlencode({"make": profile.F("Marke"), "model": profile.F("Modell")})
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 15):
        ap = json_aus_skript(abrufen(f"{BASIS}/search?{q}" + (f"&page={seite}" if seite > 1 else "")))["props"]["pageProps"].get("__APOLLO_STATE__") or {}
        g = re.search(r'"totalCount": ?(\d+)', json.dumps(ap.get("ROOT_QUERY") or {}))
        gesamt = int(g.group(1)) if g else 0
        knoten = [v for k, v in ap.items() if k.startswith(("AuctionVehicleSearchNode", "ListingVehicleSearchNode"))]
        for v in knoten:
            fz = _umwandeln(v)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(knoten)
        if len(knoten) < 33 or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Fahrzeugen gelesen")
    return list(funde.values())


def _umwandeln(v: dict):
    auktion = v.get("__typename") == "AuctionVehicleSearchNode"
    if (v.get("status") or v.get("listingStatus")) not in ("ACTIVE", "LISTED"):
        return None
    jahr, marke, modell = v.get("year") or "", v.get("make") or "", v.get("model") or ""
    titel = v.get("auctionTitle") or f"{jahr} {marke} {modell}"
    geld = (v.get("currentHighestBid") if auktion else v.get("askedPrice")) or {}
    ort = v.get("location") or {}
    slug = re.sub(r"[^A-Za-z0-9]+", "-", f"{jahr} {marke} {modell}").strip("-")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=v["id"], titel=titel, link=f"{BASIS}/{'auction' if auktion else 'classified'}/{slug}/{v['id']}",
        land_code="US", preis=(geld.get("amount") or 0) / 100 or None, waehrung="USD",
        modelljahr=int(jahr) if str(jahr).isdigit() else None, modell=f"{marke} {modell}",
        ort=", ".join(x for x in (ort.get("city"), ort.get("state")) if x),
        fotos=[(v.get("mainPhoto") or {}).get("url")] if (v.get("mainPhoto") or {}).get("url") else [],
        art="Auktion" if auktion else "Festpreis", auktion_ende=v.get("endDateTime") if auktion else None,
        beschreibung=("Auktion – Preis ist das aktuelle Gebot" + (" (mit Mindestpreis)" if v.get("hasReserve") else "")) if auktion else "",
    )
