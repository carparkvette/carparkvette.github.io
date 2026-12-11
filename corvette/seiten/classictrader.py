"""Seiten-Modul für Classic Trader (classic-trader.com, Deutschland – Klassiker aus ganz Europa).

Die Suchseite /de/automobile/suche/<marke>/<modell>?page=N enthält die Ergebnisse als
Astro-"props" im HTML (15 Anzeigen pro Seite). robots.txt erlaubt alles.
"""
import html as _html
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "Classic Trader"
KUERZEL = "classictrader"
BASIS = "https://www.classic-trader.com/de/automobile/suche"


def _ent(v):
    """Astro speichert jeden Wert als [Typ, Wert] – 0 = einfach/Objekt, 1 = Liste."""
    if isinstance(v, list) and len(v) == 2 and isinstance(v[0], int):
        t, x = v
        if t == 0:
            return {k: _ent(y) for k, y in x.items()} if isinstance(x, dict) else x
        if t == 1:
            return [_ent(y) for y in x]
        return x
    return v


def _ergebnisse(h: str):
    for m in re.finditer(r'props="([^"]*vehicleResults[^"]*)"', h):
        p = json.loads(_html.unescape(m.group(1)))
        return _ent(p["vehicleResults"]) or []
    return None


def suchen(melde=print):
    basis = f"{BASIS}/{profile.F('marke')}/{profile.F('modell')}"
    funde, gelesen, letzte = {}, 0, 1
    for seite in range(1, 60):
        h = abrufen(f"{basis}?page={seite}" if seite > 1 else basis)
        r = _ergebnisse(h)
        if r is None:
            if seite == 1:
                raise SeitenFehler("Classic Trader: keine Suchergebnisse im Seitencode")
            break
        if seite == 1:
            letzte = max([1] + [int(x) for x in re.findall(r"[?&]page=(\d+)", h)])
        gelesen += len(r)
        for a in r:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        if not r or seite >= letzte:
            break
        letzte = max([letzte] + [int(x) for x in re.findall(r"[?&]page=(\d+)", h)])
    melde(f"  {gelesen} Anzeigen gelesen ({letzte} Seiten)")
    return list(funde.values())


def _umwandeln(a: dict):
    if not a.get("id") or a.get("isReplica"):
        return None
    preis = a.get("price") or {}
    auk = a.get("auction") or {}
    ist_auktion = bool(preis.get("isAuctionSale") or a.get("sellingMethod") == "auction_sale")
    betrag = None if preis.get("isOnRequest") else preis.get("originalAmount")
    if ist_auktion:
        betrag = auk.get("current_bid") or auk.get("highest_bid") or None
        if isinstance(betrag, dict):
            betrag = betrag.get("amount")
    ort = a.get("location") or {}
    v = a.get("seller") or {}
    einheit = a.get("mileageUnit")
    stand = a.get("mileageByUnit")
    bilder = [(b.get("thumbnailUrl") or {}).get("large") or b.get("originalImageUrl") for b in a.get("images") or []]
    titel = re.sub(r"^\d{4}\s*\|\s*", "", a.get("title") or "")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=titel, link=a.get("url") or a.get("canonicalUrl") or "",
        land_code=ort.get("countryCode") or "DE", preis=betrag, waehrung=preis.get("originalCurrency") or preis.get("currency") or "EUR",
        km=stand if einheit != "mls" else None, meilen=stand if einheit == "mls" else None,
        ort=", ".join(x for x in (ort.get("postalCode"), ort.get("city")) if x), modelljahr=a.get("yearOfProduction"),
        modell=titel, beschreibung=a.get("titleBySeller") or "", fotos=[b for b in bilder if b],
        verkaeufer=v.get("companyName") or ("Privat" if v.get("isPrivate") else "Händler"),
        vin=a.get("chassisNumber") or "", lat=ort.get("latitude"), lon=ort.get("longitude"), ps=a.get("powerInHp"),
        art="Auktion" if ist_auktion else "Festpreis", auktion_ende=auk.get("ends_at") or "",
        online_seit=a.get("publishDate"),
    )
