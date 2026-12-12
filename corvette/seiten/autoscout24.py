"""Seiten-Modul für AutoScout24 (DE, AT, BE, ES, FR, IT, LU, NL – alles über autoscout24.de).

AutoScout24 führt die Corvette zweimal: als eigene Marke "Corvette" (Modelle C1..C8)
und als "Chevrolet -> Corvette". Wir durchsuchen beides und prüfen selbst, ob es
eine C5 ist. Pro Suche zeigt die Seite höchstens 20 Ergebnisseiten, deshalb wird
in kleine Teilsuchen aufgeteilt.
"""
import urllib.parse

from .. import profile

from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, json_aus_skript, ps_aus_text, zahl_aus_text

NAME = "AutoScout24"
KUERZEL = "autoscout24"
BASIS = "https://www.autoscout24.de"
LAENDER = "D,A,B,E,F,I,L,NL"
MAX_SEITEN = 20

# (Marke|Modell, Erstzulassung von, bis, max. kW, min. kW) je Profil
TEILSUCHEN = {
    "c5": [
        ("16380|19713||", None, None, None, None),   # Corvette C5 (jede Erstzulassung)
        ("16380|||", 1997, 2004, None, None),        # Corvette, EZ 1997–2004
        ("16380|||", 2005, None, 310, None),         # Corvette, später zugelassen, max. 310 kW
        ("19|1689||", 1997, 2004, None, None),       # Chevrolet Corvette, EZ 1997–2004
        ("19|1689||", 2005, None, 310, None),        # Chevrolet Corvette, später zugelassen
    ],
    "c6": [
        ("16380|||", 2005, 2013, None, None),        # Corvette, EZ 2005–2013
        ("19|1689||", 2005, 2013, None, None),       # Chevrolet Corvette, EZ 2005–2013
        ("16380|||", 2014, None, 330, None),         # später zugelassen, max. 330 kW (C6 ohne Z06/ZR1; C7 hat 343+)
        ("19|1689||", 2014, None, 330, None),
    ],
    "s197": [  # Ford Mustang: 5,0-l-GT ab 290 kW (V6 und 4,6 l liegen darunter); ab EZ 2015 nur bis 312 kW (S550 GT hat 310+)
        ("29|2149||", 2010, 2014, None, 290),
        ("29|2149||", 2015, None, 312, 290),
    ],
    "bmw5f": [  # BMW 535 (Modell 1653): nur 535i mit 225 kW (535d hat 220/230 kW – Diesel nicht gesucht)
        ("13|1653||", 2013, 2018, 227, 223),
    ],
    "bmw5g": [  # BMW 540 (Modell 1654): 540i G30 250 kW (540d bis 2020 235 kW, danach auch 250 kW – Erkennung sortiert)
        ("13|1654||", 2016, 2018, 260, 245),
        ("13|1654||", 2019, 2020, 260, 245),
        ("13|1654||", 2021, 2022, 260, 245),
        ("13|1654||", 2023, 2024, 260, 245),
    ],
    "bmw5d": [  # F10/F11 Diesel: 530d (Modell 1652) 180/190 kW, 535d (1653) 220/230 kW; M550d läuft bei AutoScout24 unter M5/550 uneinheitlich
        ("13|1652||", 2010, 2010, 200, 175), ("13|1652||", 2011, 2011, 200, 175), ("13|1652||", 2012, 2012, 200, 175), ("13|1652||", 2013, 2013, 200, 175), ("13|1652||", 2014, 2014, 200, 175), ("13|1652||", 2015, 2015, 200, 175), ("13|1652||", 2016, 2016, 200, 175), ("13|1652||", 2017, 2017, 200, 175),
        ("13|1653||", 2010, 2013, 235, 215), ("13|1653||", 2014, 2018, 235, 215),
    ],
    "s550": [  # Mustang S550 V8: GT ab 310 kW, GT350/GT500 mehr; EcoBoost 233 kW, V6 220 kW
        ("29|2149||", 2015, 2017, None, 300), ("29|2149||", 2018, 2019, None, 300),
        ("29|2149||", 2020, 2021, None, 300), ("29|2149||", 2022, 2024, None, 300),
    ],
    "s4b5": [("9|2108||", 1997, 2003, 210, 180)],   # S4 B5 2.7 Biturbo 195 kW
    "s7c7": [  # Audi S7 (Modell 20155): C7 hat 309 bzw. 331 kW wie der S6
        ("9|20155||", 2012, 2015, 340, 300),
        ("9|20155||", 2016, 2019, 340, 300),
    ],
    "s6c7": [  # Audi S6 (Modell 1633): C7 hat 309 bzw. 331 kW
        ("9|1633||", 2012, 2015, 340, 300),
        ("9|1633||", 2016, 2019, 340, 300),
    ],
    # Audi S4 (2108) / S5 (19048): B8 245 kW, S5 V8 260 kW, B9 TFSI 260 kW, B9 TDI 250–255 kW
    "s4b8": [("9|2108||", 2008, 2011, 250, 240), ("9|2108||", 2012, 2014, 250, 240), ("9|2108||", 2015, 2017, 250, 240)],
    "s4b9": [("9|2108||", 2016, 2019, 265, 249), ("9|2108||", 2020, 2022, 265, 249), ("9|2108||", 2023, None, 265, 249)],
    "s5_8t": [("9|19048||", 2007, 2010, 265, 240), ("9|19048||", 2011, 2013, 265, 240), ("9|19048||", 2014, 2017, 250, 240)],
    "s5b9": [("9|19048||", 2016, 2019, 265, 249), ("9|19048||", 2020, 2022, 265, 249), ("9|19048||", 2023, None, 265, 249)],
    "c7z06": [  # Z06: 478 kW – ab 440 kW bleiben nur Z06/ZR1/C8 übrig, die Erkennung sortiert
        ("16380|||", 2014, None, None, 440),
        ("19|1689||", 2014, None, None, 440),
    ],
}


def suchen(melde=print):
    gefunden = {}
    teilsuchen = [t for p in profile.aktive() for t in TEILSUCHEN.get(p.id, [])]
    for mmmv, von, bis, kw, kw_min in teilsuchen:
        gelesen, erwartet = 0, None
        for seite in range(1, MAX_SEITEN + 1):
            daten = json_aus_skript(abrufen(_adresse(mmmv, von, bis, kw, seite, kw_min)))["props"]["pageProps"]
            if erwartet is None:
                erwartet = daten.get("numberOfResults") or 0
                if erwartet > MAX_SEITEN * 20:
                    melde(f"  Achtung: Teilsuche {mmmv} {von}-{bis} hat {erwartet} Treffer (mehr als anzeigbar)")
            inserate = daten.get("listings") or []
            gelesen += len(inserate)
            for roh in inserate:
                fz = _umwandeln(roh)
                if fz:
                    gefunden[fz.schluessel] = fz
            if seite >= (daten.get("numberOfPages") or 1) or not inserate:
                break
        melde(f"  Teilsuche {mmmv.split('|')[0]} EZ {von or '…'}–{bis or 'heute'}: {gelesen} von {erwartet} gelesen")
        if erwartet and gelesen < min(erwartet, MAX_SEITEN * 20) * 0.9:
            raise SeitenFehler(f"AutoScout24: nur {gelesen} von {erwartet} Inseraten gelesen")
    return list(gefunden.values())


def _adresse(mmmv, von, bis, kw, seite, kw_min=None):
    p = {"atype": "C", "cy": LAENDER, "damaged_listing": "include", "mmmv": mmmv,
         "sort": "age", "desc": "1", "page": seite, "ustate": "N,U"}
    if von:
        p["fregfrom"] = von
    if bis:
        p["fregto"] = bis
    if kw:
        p.update({"powerto": kw, "powertype": "kw"})
    if kw_min:
        p.update({"powerfrom": kw_min, "powertype": "kw"})
    return f"{BASIS}/lst?" + urllib.parse.urlencode(p)


def _umwandeln(l: dict):
    v = l.get("vehicle") or {}
    t = l.get("tracking") or {}
    ort = l.get("location") or {}
    verk = l.get("seller") or {}
    details = {d.get("ariaLabel"): d.get("data") for d in l.get("vehicleDetails") or []
               if not d.get("isPlaceholder")}
    titel = " ".join(x for x in (v.get("make"), v.get("model"), v.get("modelVersionInput")) if x)
    ez = (t.get("firstRegistration") or details.get("Erstzulassung") or "").replace("-", "/")
    haendler = (verk.get("dealer") or {}).get("companyName") or ""
    if verk.get("type") == "PrivateSeller":
        haendler = "Privat"
    fotos = [b.rsplit("/", 1)[0] + "/720x540.webp" if b.endswith(".webp") else b
             for b in l.get("images") or []]
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=l["id"], titel=titel, link=BASIS + (l.get("url") or ""),
        land_code=ort.get("countryCode") or "DE", preis=(l.get("price") or {}).get("priceRaw"),
        waehrung="EUR", km=zahl_aus_text(t.get("mileage")), ort=ort.get("city") or "",
        plz=ort.get("zip") or "", erstzulassung=ez, modell=f"{v.get('make', '')} {v.get('model', '')}",
        fotos=fotos, verkaeufer=haendler, ps=ps_aus_text(details.get("Leistung")),
        getriebe=details.get("Getriebe") or "",
        beschreibung=" · ".join(str(x) for x in (v.get("fuel") or details.get("Kraftstoff"), details.get("Leistung"), v.get("variant"), v.get("motorTypeName"), v.get("subtitle")) if x),
        nur_c5_modell=(v.get("model") == "C5"),
    )
