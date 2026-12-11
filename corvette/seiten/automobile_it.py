"""Seiten-Modul für Automobile.it (Italien, gehört zu mobile.de).

Die Suchseite /<marke>-<modell>?p=N enthält die Ergebnisse im Next.js-Datenblock
(pageProps.apiResults.result, 20 pro Seite).
"""
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, abrufen, json_aus_skript

NAME = "Automobile.it"
KUERZEL = "automobile_it"
FREITEXT = True   # bei BMW: je eine Suche für 535 und 540
BASIS = "https://www.automobile.it"
MONATE = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
          "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12}


def _zahl(s):
    s = re.sub(r"[^\d]", "", str(s or ""))
    return int(s) if s else None


def suchen(melde=print):
    pfad = f"{BASIS}/{profile.F('marke')}-{profile.F('modell')}"
    funde, gelesen, seiten = {}, 0, 1
    for seite in range(1, 60):
        r = json_aus_skript(abrufen(f"{pfad}?p={seite}" if seite > 1 else pfad))["props"]["pageProps"]["apiResults"]["result"]
        seiten = (r.get("page") or {}).get("totalPages") or 1
        liste = r.get("resultList") or []
        gelesen += len(liste)
        for a in liste:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        if not liste or seite >= seiten:
            break
    melde(f"  {gelesen} Anzeigen gelesen ({seiten} Seiten)")
    if seiten > 59:
        raise Teilergebnis("Automobile.it: mehr als 59 Seiten", list(funde.values()))
    return list(funde.values())


def _umwandeln(a: dict):
    if not a.get("id") or a.get("rental") or a.get("adStatus") not in (None, "ACTIVE"):
        return None
    d = a.get("details") or {}
    ez = ""
    m = re.match(r"(\w+)\s+(\d{4})", d.get("registration") or "")
    if m:
        ez = f"{MONATE.get(m.group(1).lower(), 1):02d}/{m.group(2)}"
    ps = _zahl((re.search(r"(\d+)\s*CV", d.get("formattedPower") or "") or [None, ""])[1])
    ccm = _zahl(d.get("formattedEngineCapacity"))
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=a.get("title") or "", link=BASIS + (a.get("url") or ""),
        land_code="IT", preis=_zahl(a.get("formattedPrice")), waehrung="EUR", km=_zahl(d.get("formattedKm")),
        ort=a.get("location") or "", erstzulassung=ez, modell=a.get("title") or "",
        beschreibung=f"{a.get('shortDescription') or ''} · {d.get('fuelEmissions') or ''}",
        fotos=[u + "?rule=ad-1280.jpeg" for u in (a.get("imageUrls") or [])[:12]],
        verkaeufer=a.get("dealerName") or ("Privat" if a.get("sellerType") == "PRIVATE" else "Händler"),
        ps=ps, hubraum=round(ccm / 1000, 1) if ccm else None,
        getriebe={"Automatico": "Automatik", "Manuale": "Schaltgetriebe"}.get(d.get("shift"), ""),
    )
