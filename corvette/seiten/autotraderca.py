"""Seiten-Modul für AutoTrader.ca (Kanada, größte Autobörse des Landes).

AutoTrader.ca läuft auf derselben Technik wie AutoScout24: Die Suchseite /lst enthält
einen Datenblock (__NEXT_DATA__) mit 20 Inseraten pro Seite.
Filter Modelljahr: modelyearfrom / modelyearto. Preise in kanadischen Dollar (CAD).
"""
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, json_aus_skript, ps_aus_text, zahl_aus_text

NAME = "AutoTrader.ca"
KUERZEL = "autotraderca"
BASIS = "https://www.autotrader.ca"
MAX_SEITEN = 30


def suchen(melde=print):
    gefunden = {}
    for p in profile.aktive():
        von, bis = p.such_jahre
        gelesen, erwartet = 0, None
        for seite in range(1, MAX_SEITEN + 1):
            daten = json_aus_skript(abrufen(_adresse(von, bis, seite)))["props"]["pageProps"]
            if erwartet is None:
                erwartet = daten.get("numberOfResults") or 0
            inserate = daten.get("listings") or []
            gelesen += len(inserate)
            for roh in inserate:
                fz = _umwandeln(roh)
                if fz:
                    gefunden[fz.schluessel] = fz
            if seite >= (daten.get("numberOfPages") or 1) or not inserate:
                break
        melde(f"  {von}–{bis}: {gelesen} von {erwartet} Inseraten gelesen")
        if erwartet and gelesen < min(erwartet, MAX_SEITEN * 20) * 0.9:
            raise SeitenFehler(f"AutoTrader.ca: nur {gelesen} von {erwartet} gelesen")
    return list(gefunden.values())


def _adresse(von, bis, seite):
    p = {"atype": "C", "cy": "CA", "offer": "N,U", "damaged_listing": "include", "cat": profile.F("atca_cat"),
         "mmmv": profile.F("atca_mmmv"), "modelyearfrom": von, "modelyearto": bis, "sort": "age", "desc": "1", "page": seite}
    return f"{BASIS}/lst?" + urllib.parse.urlencode(p, safe="|,")


def _umwandeln(l: dict):
    v = l.get("vehicle") or {}
    t = l.get("tracking") or {}
    ort = l.get("location") or {}
    verk = l.get("seller") or {}
    details = {d.get("ariaLabel"): d.get("data") for d in l.get("vehicleDetails") or []}
    titel = l.get("title") or " ".join(x for x in (v.get("make"), v.get("model"), v.get("modelVersionInput")) if x)
    if v.get("modelYear") and str(v["modelYear"]) not in titel:
        titel = f"{v['modelYear']} {titel}"
    haendler = "Privat" if verk.get("type") == "PrivateSeller" else ((verk.get("dealer") or {}).get("companyName") or "Händler")
    fotos = [b.split("/250x188")[0] + "/720x540.webp" if "/250x188" in b else b for b in l.get("images") or []]
    link = l.get("url") or ""
    if link.startswith("/"):
        link = BASIS + link
    ortname = ", ".join(x for x in (ort.get("city"), ort.get("provinceCode")) if x)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=l["id"], titel=titel, link=link, land_code="CA",
        preis=(l.get("price") or {}).get("priceRaw"), waehrung="CAD",
        km=zahl_aus_text(t.get("mileage")), ort=ortname, plz=ort.get("zip") or "",
        modelljahr=v.get("modelYear"), modell=f"{v.get('make', '')} {v.get('model', '')} {v.get('modelVersionInput') or ''}",
        beschreibung=l.get("description") or "", fotos=fotos, verkaeufer=haendler,
        ps=ps_aus_text(details.get("Power")), getriebe=v.get("transmission") or details.get("Transmission") or "",
    )
