"""Seiten-Modul für Kijiji.ca (Kanada, größte Kleinanzeigen-Seite – Autos ganz Kanada).

Die Suchseite /b-cars-trucks/canada/<wörter>/[page-N/]k0c174l0 enthält die Anzeigen im
Next.js-Datenblock (__APOLLO_STATE__, 40 pro Seite, mit Jahr, km, VIN).
"""
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, json_aus_skript

NAME = "Kijiji.ca (Kanada)"
KUERZEL = "kijiji"
FREITEXT = True
BASIS = "https://www.kijiji.ca"


def suchen(melde=print):
    wort = re.sub(r"[^a-z0-9]+", "-", f"{profile.F('marke')} {profile.F('modell')}".lower()).strip("-")
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 30):
        url = f"{BASIS}/b-cars-trucks/canada/{wort}/" + (f"page-{seite}/" if seite > 1 else "") + "k0c174l0"
        ap = json_aus_skript(abrufen(url))["props"]["pageProps"]["__APOLLO_STATE__"]
        s = next((v for k, v in ap["ROOT_QUERY"].items() if k.startswith("searchResultsPageByUrl")), {})
        gesamt = ((s.get("pagination") or {}).get("totalCount")) or 0
        liste = [v for k, v in ap.items() if k.startswith("AutosListing")]
        for a in liste:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(liste)
        if not liste or seite * 40 >= gesamt:
            break
    melde(f"  {gelesen} Anzeigen gelesen (von {gesamt})")
    return list(funde.values())


def _umwandeln(a: dict):
    at = {x.get("canonicalName"): (x.get("canonicalValues") or [""])[0] for x in ((a.get("attributes") or {}).get("all") or [])}
    preis = (a.get("price") or {}).get("amount")
    km = at.get("carmileageinkms")
    ort = a.get("location") or {}
    adresse = ort.get("address") or ""
    prov = re.search(r",\s*([A-Z]{2}),?\s*[A-Z]\d[A-Z]", adresse)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("id"), titel=a.get("title") or "", link=a.get("url") or "",
        land_code="CA", preis=preis / 100 if preis else None, waehrung="CAD",
        km=int(km) if km and km.isdigit() else None, modelljahr=int(at["caryear"]) if (at.get("caryear") or "").isdigit() else None,
        modell=f"{at.get('carmake', '')} {at.get('carmodel', '')} {at.get('cartrim', '')}",
        beschreibung=a.get("description") or "", vin=(at.get("vin") or "").upper(),
        fotos=[u.replace("kijijica-200-jpg", "kijijica-960-jpg") for u in (a.get("imageUrls") or [])[:12]],
        ort=(ort.get("name") or "") + (f", {prov.group(1)}" if prov else ""),
        verkaeufer="Privat" if at.get("forsaleby") == "ownr" else "Händler",
        getriebe={"automatic": "Automatik", "manual": "Schaltgetriebe"}.get(at.get("transmission", ""), ""),
    )
