"""Seiten-Modul für Kavak (Mexiko – Gebrauchtwagenhändler mit eigenen Filialen).

/mx/seminuevos/<marke>/<modell>?page=N (ab 0) enthält im Next.js-Datenstrom "results.cars"
mit Jahr, km, Version, Getriebe, Preis (MXN) und Ort. robots.txt erlaubt die Seiten.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "Kavak (Mexiko)"
KUERZEL = "kavak"
BASIS = "https://www.kavak.com/mx/seminuevos"


def _liste(h: str) -> tuple[int, list]:
    s = "".join(json.loads('"' + m + '"') for m in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', h))
    m = re.search(r'"results":\{"resultsQuantity":"(\d+)[^"]*","cars":', s)
    if not m:
        return 0, []
    return int(m.group(1)), json.JSONDecoder().raw_decode(s, m.end())[0]


def suchen(melde=print):
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(0, 30):
        gesamt, autos = _liste(abrufen(f"{BASIS}/{profile.F('marke')}/{profile.F('modell')}" + (f"?page={seite}" if seite else "")))
        autos = [a for a in autos if a.get("subtitle")]   # ohne Untertitel = Werbekachel
        for a in autos:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(autos)
        if not autos or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Autos gelesen")
    return list(funde.values())


def _umwandeln(a: dict):
    teile = [x.strip() for x in (a.get("subtitle") or "").split("•")]
    jahr = teile[0] if teile and re.fullmatch(r"(19|20)\d\d", teile[0]) else ""
    km = next((int(re.sub(r"\D", "", x)) for x in teile if x.endswith("km")), None)
    version = teile[2] if len(teile) > 2 else ""
    titel = f"{(a.get('title') or '').replace('•', '').strip()} {jahr} {version}".strip()
    preis = re.sub(r"\D", "", a.get("mainPrice") or "")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("id") or a.get("url"), titel=titel, link=a.get("url") or "", land_code="MX",
        preis=int(preis) if preis else None, waehrung="MXN", km=km, erstzulassung=jahr, modell=titel,
        ort=a.get("footerInfo") or "", getriebe={"Automático": "Automatik", "Manual": "Schaltgetriebe"}.get(teile[-1] if teile else "", ""),
        fotos=["https://images.prd.kavak.io/" + a["image"]] if a.get("image") else [], verkaeufer="Händler (Kavak)",
    )
