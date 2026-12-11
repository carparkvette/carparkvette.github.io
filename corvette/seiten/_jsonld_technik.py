"""Gemeinsame Technik für Seiten, die ihre Trefferliste als schema.org-Daten (JSON-LD) mitliefern.

Viele Autobörsen schreiben jedes Auto als "Car", "Product", "Vehicle" oder "Offer" in einen
<script type="application/ld+json">-Block. Daraus lesen wir Titel, Link, Preis, Baujahr, km, Bild.
Ein Seiten-Modul gibt nur noch an, wie die Such-Adresse für Seite 1, 2, 3 … aussieht.
"""
import html as html_lib
import json
import re

from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, abrufen, zahl_aus_text

AUTO_TYPEN = {"Car", "Vehicle", "Product", "Offer", "IndividualProduct", "MotorizedBicycle"}


def _typen(x) -> set:
    t = x.get("@type")
    return set(t) if isinstance(t, list) else {t}


def _objekte(d):
    """Alle Auto-Objekte aus einem JSON-LD-Block (auch in ItemList/@graph verschachtelt)."""
    if isinstance(d, list):
        for x in d:
            yield from _objekte(x)
        return
    if not isinstance(d, dict):
        return
    if "@graph" in d:
        yield from _objekte(d["@graph"])
    if "itemListElement" in d:
        for e in d["itemListElement"] or []:
            if isinstance(e, dict) and isinstance(e.get("item"), dict):
                e = {**e["item"], **{k: v for k, v in e.items() if k not in ("item", "@type", "position")}}
            yield from _objekte(e)
        return
    if _typen(d) & AUTO_TYPEN and (d.get("url") or (isinstance(d.get("offers"), dict) and d["offers"].get("url"))):
        yield d
        return
    # z. B. SearchResultsPage -> mainEntity -> ItemList
    for schluessel in ("mainEntity", "hasPart", "about"):
        if isinstance(d.get(schluessel), (dict, list)):
            yield from _objekte(d[schluessel])


def _preis(v):
    """Preis aus JSON-LD: "149995.00" ist 149.995 (Punkt = Dezimalzeichen), sonst wie zahl_aus_text."""
    if isinstance(v, (int, float)):
        return v
    s = str(v or "").strip()
    if re.fullmatch(r"\d+(?:\.\d{1,2})?", s):
        return float(s)
    return zahl_aus_text(s)


def _text(v) -> str:
    if isinstance(v, dict):
        v = v.get("name") or v.get("value") or ""
    if isinstance(v, list):
        v = " ".join(_text(x) for x in v)
    return html_lib.unescape(str(v or "")).strip()


def autos(html: str) -> list[dict]:
    """Liest alle Autos aus den JSON-LD-Blöcken einer Seite."""
    ergebnis = []
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            d = json.loads(block.strip())
        except ValueError:
            continue
        for o in _objekte(d):
            angebot = o.get("offers") or {}
            if isinstance(angebot, list):
                angebot = angebot[0] if angebot else {}
            km = o.get("mileageFromOdometer") or {}
            einheit = (km.get("unitCode") or km.get("unitText") or "") if isinstance(km, dict) else ""
            km_wert = zahl_aus_text(km.get("value") if isinstance(km, dict) else km)
            bild = o.get("image")
            if isinstance(bild, list):
                bild = bild[0] if bild else ""
            if isinstance(bild, dict):
                bild = bild.get("url") or bild.get("contentUrl") or ""
            ergebnis.append({
                "titel": re.sub(r"\s*\[[A-Z0-9-]{5,10}\]|\s*\|\s*AutoTrack$", "", _text(o.get("name"))),
                "link": o.get("url") or angebot.get("url") or "",
                "preis": _preis(angebot.get("price") if angebot else o.get("price")),
                "waehrung": (angebot.get("priceCurrency") if angebot else o.get("priceCurrency")) or "",
                "jahr": zahl_aus_text(o.get("vehicleModelDate") or o.get("productionDate") or o.get("modelDate"))
                        or zahl_aus_text((re.findall(r"\(((?:19|20)\d\d)\)\s*$", _text(o.get("name"))) or [None])[0]),
                "km": km_wert if einheit.upper() not in ("SMI", "MI", "MILES") else None,
                "meilen": km_wert if einheit.upper() in ("SMI", "MI", "MILES") else None,
                "bild": bild or "",
                "vin": _text(o.get("vehicleIdentificationNumber")),
                "beschreibung": " · ".join(x for x in (_text(o.get("vehicleConfiguration")), _text(o.get("vehicleEngine")),
                                                       _text(o.get("description"))[:3000]) if x),
                "ort": _text(((angebot.get("seller") or {}).get("address") or {}).get("addressLocality")) if isinstance(angebot.get("seller"), dict) else "",
                "verkaeufer": _text((angebot.get("seller") or {}).get("name")) if isinstance(angebot.get("seller"), dict) else "",
                "farbe": _text(o.get("color")),
                "getriebe": _text(o.get("vehicleTransmission")),
                "marke": _text(o.get("brand")),
                "modell": _text(o.get("model")),
            })
    return ergebnis


def suchen(seiten_adresse, kuerzel: str, land: str, waehrung: str, melde=print, max_seiten: int = 20,
           filter_fn=None, pause: float | None = None, ort_fn=None) -> list:
    """seiten_adresse(n) -> Adresse der n-ten Trefferseite (n beginnt bei 1).
    Blättert, bis eine Seite keine neuen Autos mehr bringt."""
    funde, gesehen = {}, set()
    seite = 0
    for seite in range(1, max_seiten + 1):
        try:
            h = abrufen(seiten_adresse(seite), **({"pause": pause} if pause else {}))
        except SeitenFehler:
            if seite == 1:
                raise
            raise Teilergebnis(f"{kuerzel}: Seite {seite} nicht geladen", list(funde.values()))
        liste = [a for a in autos(h) if a["link"] and a["link"] not in gesehen]
        if not liste and not autos(h):
            # manche Seiten liefern die Liste nicht bei jedem Abruf mit – einmal neu laden
            h = abrufen(seiten_adresse(seite), **({"pause": pause} if pause else {}))
            liste = [a for a in autos(h) if a["link"]]
        if not liste:
            break
        for a in liste:
            gesehen.add(a["link"])
            if filter_fn and not filter_fn(a):
                continue
            fz = fahrzeug_bauen(
                quelle=kuerzel, quell_id=re.sub(r"\W+", "-", a["link"].split("://", 1)[-1])[-120:], titel=a["titel"],
                link=a["link"], land_code=land, preis=a["preis"], waehrung=a["waehrung"] or waehrung,
                km=a["km"], meilen=a["meilen"], modelljahr=a["jahr"], modell=f"{a['marke']} {a['modell']}".strip(),
                beschreibung=a["beschreibung"], fotos=[a["bild"]] if a["bild"] else [], vin=a["vin"],
                farbe=a["farbe"], getriebe=a["getriebe"], ort=ort_fn(a) if ort_fn else a["ort"], verkaeufer=a["verkaeufer"])
            if fz:
                funde[fz.schluessel] = fz
        if seite_ist_letzte(h, seite):
            break
    melde(f"  {len(gesehen)} Anzeigen auf {seite} Seite(n) gelesen")
    return list(funde.values())


def seite_ist_letzte(h: str, seite: int) -> bool:
    return False
