"""Gemeinsame Technik von Marktplaats.nl und 2dehands.be (gleicher Betreiber).

Beide Seiten haben dieselbe Suchschnittstelle (/lrp/api/search), die auch ihre
eigene Webseite benutzt. Kategorie 91 = Autos (ohne Ersatzteile und Modellautos).
"""
import json
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, zahl_aus_text

PRO_SEITE = 30
PREISART = {"FIXED": "Festpreis", "MIN_BID": "Verhandlungsbasis", "FAST_BID": "Gebote",
            "ON_REQUEST": "auf Anfrage", "SEE_DESCRIPTION": "siehe Beschreibung", "NOTK": "auf Anfrage"}
LAND = {"Nederland": "NL", "België": "BE", "Belgique": "BE", "Duitsland": "DE", "Deutschland": "DE",
        "Frankrijk": "FR", "Luxemburg": "LU"}


def suchen(basis: str, kuerzel: str, heimatland: str, melde=print):
    funde, gelesen, gesamt = {}, 0, None
    for offset in range(0, 3000, PRO_SEITE):
        p = {"query": profile.F("modell"), "l1CategoryId": 91, "limit": PRO_SEITE, "offset": offset}
        daten = json.loads(abrufen(f"{basis}/lrp/api/search?" + urllib.parse.urlencode(p),
                                   kopfzeilen={"Accept": "application/json"}))
        gesamt = daten.get("totalResultCount", 0)
        inserate = daten.get("listings") or []
        gelesen += len(inserate)
        for l in inserate:
            fz = _umwandeln(l, basis, kuerzel, heimatland)
            if fz:
                funde[fz.schluessel] = fz
        if not inserate or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Corvette-Anzeigen gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"{basis}: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _umwandeln(l: dict, basis: str, kuerzel: str, heimatland: str):
    at = {a["key"]: a.get("value") for a in (l.get("attributes") or []) + (l.get("extendedAttributes") or [])}
    preis = l.get("priceInfo") or {}
    ort = l.get("location") or {}
    bilder = [b.get("extraExtraLargeUrl") or b.get("largeUrl") or b.get("url") for b in l.get("pictures") or []]
    if not bilder:
        bilder = ["https:" + u if u.startswith("//") else u for u in l.get("imageUrls") or []]
    return fahrzeug_bauen(
        quelle=kuerzel, quell_id=l["itemId"], titel=l.get("title") or "",
        link=basis + (l.get("vipUrl") or ""), land_code=LAND.get(ort.get("countryName"), heimatland),
        preis=(preis.get("priceCents") or 0) / 100 or None, waehrung="EUR",
        km=zahl_aus_text(at.get("mileage")), ort=ort.get("cityName") or "",
        erstzulassung=at.get("constructionYear") or "",
        beschreibung=l.get("categorySpecificDescription") or l.get("description") or "",
        fotos=bilder, verkaeufer=(l.get("sellerInformation") or {}).get("sellerName") or "",
        lat=ort.get("latitude"), lon=ort.get("longitude"),
        ps=round(zahl_aus_text(at.get("enginePowerKW")) * 1.36) if at.get("enginePowerKW") else None,
        getriebe=at.get("transmission") or "", art=PREISART.get(preis.get("priceType"), "Festpreis"),
        schaden=at.get("condition") if (at.get("condition") or "").lower() in ("schadeauto", "beschadigd", "defect", "endommagé") else "",
    )
