"""Seiten-Modul für Sauto.cz (Tschechien).

Sauto hat eine offene Such-Schnittstelle (/api/v1/items/search), die auch die
eigene Webseite benutzt. Sie liefert Baujahr, Erstzulassung, km, Preis (CZK), Ort, Fotos.
"""
import json
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "Sauto.cz"
KUERZEL = "sauto"
BASIS = "https://www.sauto.cz"
PRO_SEITE = 100


def suchen(melde=print):
    funde, gelesen, gesamt = {}, 0, None
    for offset in range(0, 5000, PRO_SEITE):
        p = {"manufacturer_model_seo": f"{profile.F('marke')}:{profile.F('modell')}", "category_id": 838,
             "limit": PRO_SEITE, "offset": offset}
        daten = json.loads(abrufen(f"{BASIS}/api/v1/items/search?" + urllib.parse.urlencode(p),
                                   kopfzeilen={"Accept": "application/json"}))
        gesamt = (daten.get("pagination") or {}).get("total", 0)
        ergebnisse = daten.get("results") or []
        gelesen += len(ergebnisse)
        for r in ergebnisse:
            fz = _umwandeln(r)
            if fz:
                funde[fz.schluessel] = fz
        if not ergebnisse or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Corvette-Anzeigen gelesen")
    if gesamt and gelesen < gesamt * 0.9:
        raise SeitenFehler(f"Sauto: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _datum(text) -> str:
    """'2002-01-01' -> '01/2002'"""
    return f"{text[5:7]}/{text[:4]}" if text and len(text) >= 7 else ""


def _umwandeln(r: dict):
    ort = r.get("locality") or {}
    fotos = []
    for b in r.get("images") or []:
        url = b.get("url") or ""
        # Bildgröße wie auf der Sauto-Webseite (andere Formate lehnt der Bildserver ab)
        fotos.append(("https:" + url if url.startswith("//") else url)
                     + "?fl=exf|res,1024,768,1|wrm,/watermark/sauto.png,10,10|jpg,80,,1")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=r["id"], titel=r.get("name") or "",
        link=f"{BASIS}/osobni/detail/{profile.F('marke')}/{profile.F('modell')}/{r['id']}", land_code="CZ",
        preis=r.get("price"), online_seit=r.get("create_date"), waehrung="CZK", km=r.get("tachometer"),
        ort=", ".join(x for x in (ort.get("municipality"), ort.get("district")) if x),
        plz=ort.get("zip") or "",
        erstzulassung=_datum(r.get("in_operation_date") or r.get("manufacturing_date")),
        modell=profile.F("voll"), fotos=fotos,
        getriebe=(r.get("gearbox_cb") or {}).get("name") or "",
        art="Verhandlungsbasis" if r.get("price_by_agreement") else "Festpreis",
    )
