"""Seiten-Modul für duPont REGISTRY (USA – Händler für Sport- und Luxusautos).

Je Baujahr gibt es eine Seite /used-<jahr>-<marke>-<modell>-for-sale(?page=N) mit den Autos als
JSON-LD (ItemList mit Car/Offer: Preis, Meilen, VIN, Händler). robots.txt erlaubt diese Seiten.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "duPont REGISTRY (USA)"
KUERZEL = "dupont"
BASIS = "https://www.dupontregistry.com"


def _liste(h: str) -> list:
    for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', h, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("@type") == "ItemList":
            return [x.get("item") or {} for x in d.get("itemListElement") or []]
    return []


def suchen(melde=print):
    marke, modell = profile.F("marke"), profile.F("modell")
    jahre = sorted({j for p in profile.aktive() for j in p.modelljahre})
    funde, gelesen = {}, 0
    for jahr in jahre:
        for seite in range(1, 10):
            url = f"{BASIS}/used-{jahr}-{marke}-{modell}-for-sale" + (f"?page={seite}" if seite > 1 else "")
            try:
                autos = _liste(abrufen(url, pause=2.0))
            except SeitenFehler as f:
                if "404" in str(f):
                    break
                raise
            neu = 0
            for a in autos:
                if int(a.get("vehicleModelDate") or 0) != jahr:
                    continue   # Füllmaterial anderer Baujahre
                fz = _umwandeln(a)
                gelesen += 1
                if fz and fz.schluessel not in funde:
                    funde[fz.schluessel] = fz
                    neu += 1
            if len(autos) < 15 or not neu:
                break
    melde(f"  {gelesen} Anzeigen aus {len(jahre)} Baujahren gelesen")
    return list(funde.values())


def _umwandeln(a: dict):
    angebot = a.get("offers") or {}
    if "InStock" not in (angebot.get("availability") or "InStock"):
        return None
    haendler = angebot.get("seller") or {}
    adr = haendler.get("address") or {}
    m = re.search(r"/(\d+)/?$", a.get("url") or "")
    if not m:
        return None
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=m.group(1), titel=a.get("name") or "", link=a["url"], land_code="US",
        preis=angebot.get("price"), waehrung=angebot.get("priceCurrency") or "USD",
        meilen=(a.get("mileageFromOdometer") or {}).get("value"), modelljahr=a.get("vehicleModelDate"),
        modell=f"{(a.get('brand') or {}).get('name', '')} {a.get('model') or ''}",
        beschreibung=f"{a.get('description') or ''} · {a.get('color') or ''} / {a.get('vehicleInteriorColor') or ''}",
        vin=a.get("vehicleIdentificationNumber") or "", fotos=[a["image"]] if a.get("image") else [],
        verkaeufer=haendler.get("name") or "Händler",
        ort=", ".join(x for x in (adr.get("addressLocality"), adr.get("addressRegion")) if x),
        plz=adr.get("postalCode") or "",
    )
