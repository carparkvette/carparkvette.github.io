"""Seiten-Modul für AUTO.RIA (Ukraine – größte Autobörse, sehr viele US-Importe).

Die Katalogseite /uk/legkovie/<marke>/<modell>/?page=N enthält die Karten im Datenblock
window.__PINIA__ (20 pro Seite, Preis in USD). robots.txt sperrt nur /api/ u. ä.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "AUTO.RIA (Ukraine)"
KUERZEL = "autoria"
BASIS = "https://auto.ria.com"


def _karten(h: str) -> list:
    i = h.find("window.__PINIA__ = ")
    if i < 0:
        return []
    d, _ = json.JSONDecoder().raw_decode(h[i + len("window.__PINIA__ = "):])
    karten = []

    def lauf(o):
        if isinstance(o, dict):
            karte = o.get("advertisementCard")
            if isinstance(karte, dict) and isinstance(karte.get("data"), dict):
                karten.append(karte["data"])
            for v in o.values():
                lauf(v)
        elif isinstance(o, list):
            for v in o:
                lauf(v)
    lauf(d)
    return karten


def suchen(melde=print):
    pfad = f"{BASIS}/uk/legkovie/{profile.F('marke')}/{profile.F('modell')}/"
    funde, gesamt = {}, 0
    for seite in range(1, 40):
        try:
            h = abrufen(pfad + (f"?page={seite}" if seite > 1 else ""))
        except SeitenFehler:
            if seite == 1:
                raise
            break   # hinter der letzten Seite antwortet die Seite mit 404
        if seite == 1:
            m = re.search(r"Більше\s+(\d+)\s+оголошен", h)
            gesamt = int(m.group(1)) if m else 0
        vorher = len(funde)
        neu_ids = 0
        for a in _karten(h):
            if a.get("type") != "Auto" or not a.get("id"):
                continue
            neu_ids += 1
            fz = _umwandeln(a, h)
            if fz:
                funde[fz.schluessel] = fz
        if not neu_ids or seite * 20 >= gesamt or (len(funde) == vorher and seite > 1 and neu_ids < 20):
            break
    melde(f"  {gesamt} Anzeigen laut Seite, {len(funde)} passende gelesen")
    return list(funde.values())


def _info(a: dict, stil: str) -> str:
    for b in a.get("basicInfo") or []:
        if ((b.get("icon") or {}).get("data") or {}).get("style") == stil:
            return b.get("content") or ""
    return ""


def _umwandeln(a: dict, h: str):
    aid = a["id"]
    titel = ((a.get("title") or {}).get("content") or "").strip()
    unter = a.get("subtitle") or ""
    link = re.search(r'"link":"(https://auto\.ria\.com/uk/auto_[a-z0-9_\-]+_' + str(aid) + r'\.html)"', h)
    km_txt = _info(a, "ic_16_speedometer")
    km = re.search(r"(\d+)\s*тис", km_txt)
    kraftstoff = _info(a, "ic_16_fuel")
    hub = re.search(r"(\d+(?:[.,]\d)?)\s*л", kraftstoff)
    getriebe = _info(a, "ic_16_transmission")
    jahr = re.search(r"\b(19[5-9]\d|20[0-3]\d)\b", titel)
    fotos = [(p.get("formats") or {}).get("large") or p.get("src") for p in (a.get("photos") or []) if p.get("src")]
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=aid, titel=f"{titel} {unter}".strip(),
        link=link.group(1) if link else f"{BASIS}/uk/auto_{aid}.html", land_code="UA",
        preis=(a.get("price") or {}).get("USD"), waehrung="USD",
        km=int(km.group(1)) * 1000 if km else None, modelljahr=int(jahr.group(1)) if jahr else None,
        modell=f"{titel} {unter}", beschreibung=f"{((a.get('description') or {}).get('content') or '')} · {kraftstoff}",
        fotos=fotos[:12], hubraum=float(hub.group(1).replace(",", ".")) if hub else None,
        ort=_info(a, "ic_16_location"),
        getriebe="Schaltgetriebe" if "Механ" in getriebe else "Automatik" if getriebe else "",
    )
