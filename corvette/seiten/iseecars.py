"""Seiten-Modul für iSeeCars (USA – sammelt Händler- und Privatangebote, günstigste zuerst).

Nur EINMAL AM TAG je Familie (Bot-Schutz), nur die erste Seite /used-cars/used-<marke>-<modell>-for-sale
mit 20 Autos als JSON-LD (VIN, Meilen, Preis). Bei einer Bot-Prüfung wird für heute aufgehört.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen, abrufen, bot_pruefung

NAME = "iSeeCars (USA, 1× täglich)"
KUERZEL = "iseecars"
EINMAL_AM_TAG = True
BASIS = "https://www.iseecars.com"


def suchen(melde=print):
    try:
        h = abrufen(f"{BASIS}/used-cars/used-{profile.F('marke')}-{profile.F('modell')}-for-sale", versuche=1)
    except SeitenFehler as f:
        raise Uebersprungen(f"heute gesperrt ({f}) – morgen wieder") from f
    if bot_pruefung(h) or "listing-card" not in h:
        raise Uebersprungen("Bot-Prüfung oder leere Seite – heute nicht weiter")
    autos = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("@type") in ("Car", "Vehicle") and d.get("sku"):
            autos.append((d, h[m.end():m.end() + 6000]))
    funde = {}
    for d, k in autos:
        fz = _umwandeln(d, k)
        if fz:
            funde[fz.schluessel] = fz
    melde(f"  {len(autos)} Autos gelesen (nur erste Seite, günstigste zuerst)")
    raise Teilergebnis("nur die erste Seite (1× täglich)", list(funde.values()))


def _umwandeln(d: dict, k: str):
    angebot = d.get("offers") or {}
    link = re.search(r'data-listing-url="([^"]+)"', k)
    bild = re.search(r'<img[^>]+src="(https://t\d\.iseecars\.com/img/[^"]+)"', k)
    infos = re.search(r'class="card__list-info[^"]*">(.*?)</ul>', k, re.S)
    li = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<li>(.*?)</li>", infos.group(1), re.S)] if infos else []
    ort = next((x for x in li if re.search(r",\s*[A-Z]{2}$", x)), "")
    titel = re.sub(r"\s*-\s*[\d,]+\s*mi$", "", d.get("name") or "")
    jahr = re.match(r"(19|20)\d\d", titel)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=d["sku"], titel=titel, link=link.group(1) if link else BASIS, land_code="US",
        preis=angebot.get("price"), waehrung=angebot.get("priceCurrency") or "USD", meilen=d.get("mileageFromOdometer"),
        modelljahr=int(jahr.group(0)) if jahr else None, vin=d.get("vehicleIdentificationNumber") or "",
        modell=f"{d.get('brand', '')} {d.get('model', '')}", farbe=d.get("color") or "",
        fotos=[bild.group(1)] if bild else [], ort=ort,
        verkaeufer="Privat" if "For Sale By Owner" in k[:3000] else "Händler",
    )
