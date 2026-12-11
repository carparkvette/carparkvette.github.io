"""Seiten-Modul für ViaBOVAG (Niederlande – BOVAG-Händler mit Garantie).

/auto/merk-<marke>/model-<modell>/pagina-N enthält im Next.js-Datenstrom "searchResults"
(Titel, Preis, km, Jahr/Monat, PS, Händler). robots.txt erlaubt die Seiten.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "ViaBOVAG (NL)"
KUERZEL = "viabovag"
BASIS = "https://www.viabovag.nl"


def _ergebnis(h: str) -> dict:
    s = "".join(json.loads('"' + m + '"') for m in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', h))
    for m in re.finditer(r'"searchResults":\{', s):
        try:
            e = json.JSONDecoder().raw_decode(s, m.end() - 1)[0]
        except ValueError:
            continue
        if isinstance(e.get("results"), list):
            return e
    return {}


def suchen(melde=print):
    pfad = f"{BASIS}/auto/merk-{profile.F('marke')}/model-{profile.F('modell')}"
    funde, gelesen, gesehen, gesamt = {}, 0, set(), 0
    for seite in range(1, 60):
        e = _ergebnis(abrufen(pfad + (f"/pagina-{seite}" if seite > 1 else "")))
        gesamt = e.get("count") or gesamt
        autos = [a for a in e.get("results") or [] if a.get("id") not in gesehen]
        if not autos:
            break
        for a in autos:
            gesehen.add(a.get("id"))
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(autos)
        if gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Autos gelesen")
    return list(funde.values())


def _umwandeln(a: dict):
    v = a.get("vehicle") or {}
    firma = a.get("company") or {}
    if not a.get("id"):
        return None
    km = v.get("mileage") if v.get("mileageUnit") in (None, "kilometer") else None
    meilen = v.get("mileage") if v.get("mileageUnit") == "mijl" else None
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=a.get("title") or "", link=a.get("url") or "", land_code="NL",
        preis=a.get("price"), waehrung="EUR", km=km, meilen=meilen,
        erstzulassung=f"{v['month']:02d}/{v['year']}" if v.get("year") and v.get("month") else str(v.get("year") or ""),
        modell=f"{v.get('brand', '')} {v.get('model', '')} {v.get('commercialVersion') or ''}",
        ps=v.get("enginePower"), farbe=v.get("color") or "",
        getriebe={"Automatisch": "Automatik", "Handgeschakeld": "Schaltgetriebe"}.get(v.get("transmissionType"), ""),
        fotos=[a["imageUrl"]] if a.get("imageUrl") else [], verkaeufer=firma.get("name") or "Händler",
        ort=firma.get("city") or "",
        beschreibung=f"BOVAG-Händler · Garantie: {v.get('bovagWarranty') or '–'} · {v.get('condition') or ''}",
    )
