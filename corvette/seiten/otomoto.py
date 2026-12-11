"""Seiten-Modul für Otomoto.pl (Polen, gehört zu OLX – die Autos von OLX.pl stehen hier).

Die Suchseite /osobowe/chevrolet/corvette enthält die Ergebnisse im Next.js-Datenblock
(urqlState -> advertSearch), 32 Anzeigen pro Seite.
"""
import json

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, json_aus_skript

NAME = "Otomoto"
KUERZEL = "otomoto"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i
BASIS = "https://www.otomoto.pl/osobowe"


def suchen(melde=print, basis=None, kuerzel=KUERZEL, land="PL", name=NAME):
    basis = basis or f"{BASIS}/{profile.F('marke')}/{profile.F('modell')}"
    funde, gelesen, gesamt = {}, 0, None
    for seite in range(1, 40):
        suche = _suchergebnis(abrufen(f"{basis}?page={seite}" if seite > 1 else basis))
        gesamt = suche.get("totalCount", 0)
        kanten = suche.get("edges") or []
        gelesen += len(kanten)
        for k in kanten:
            fz = _umwandeln(k.get("node") or {}, kuerzel, land)
            if fz:
                funde[fz.schluessel] = fz
        if not kanten or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"{name}: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _suchergebnis(html: str) -> dict:
    zustand = json_aus_skript(html)["props"]["pageProps"].get("urqlState") or {}
    for eintrag in zustand.values():
        daten = eintrag.get("data")
        daten = json.loads(daten) if isinstance(daten, str) else (daten or {})
        if "advertSearch" in daten:
            return daten["advertSearch"]
    raise SeitenFehler("Otomoto: keine Suchergebnisse im Seitencode")


def _umwandeln(n: dict, kuerzel=KUERZEL, land="PL"):
    if not n.get("id"):
        return None
    p = {x["key"]: x.get("value") for x in n.get("parameters") or []}
    geld = ((n.get("price") or {}).get("amount") or {})
    ort = n.get("location") or {}
    stadt = (ort.get("city") or {}).get("name") or ""
    region = (ort.get("region") or {}).get("name") or ""
    bild = (n.get("thumbnail") or {})
    verk = n.get("seller") or {}
    return fahrzeug_bauen(
        quelle=kuerzel, quell_id=n["id"],
        titel=" ".join(x for x in (n.get("title"), n.get("shortDescription")) if x),
        link=n.get("url") or "", online_seit=n.get("createdAt"), land_code=land, preis=geld.get("units"),
        waehrung=geld.get("currencyCode") or "PLN", km=p.get("mileage"),
        ort=", ".join(x for x in (stadt, region) if x), erstzulassung=p.get("year") or p.get("first_registration_year") or "",
        modell=f"{p.get('make', '')} {p.get('model', '')}",
        fotos=[bild.get("x2") or bild.get("x1")] if bild else [],
        verkaeufer="Privat" if verk.get("__typename") == "PrivateSeller" else (verk.get("name") or "Händler"),
        ps=int(p["engine_power"]) if (p.get("engine_power") or "").isdigit() else None,
        hubraum=round(int(p["engine_capacity"]) / 1000, 1) if (p.get("engine_capacity") or "").isdigit() else None,
        getriebe={"automatic": "Automatik", "manual": "Schaltgetriebe"}.get(p.get("gearbox"), ""),
        schaden="beschädigt (laut Anzeige)" if p.get("damaged") in ("1", "true") else "",
    )
