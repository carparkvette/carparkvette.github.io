"""Seiten-Modul für MercadoLibre Mexiko (größter Marktplatz Lateinamerikas, viele US-Corvettes).

Seiten mit "_Desde_" (Blättern) sind laut robots.txt gesperrt – darum wird je Profil nach
Baujahren gesucht: /<marke>/<modell>/<von>-<bis>/ (bis 48 Anzeigen, Daten als "polycard").
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, abrufen

NAME = "MercadoLibre (Mexiko)"
KUERZEL = "mercadolibre"
BASIS = "https://autos.mercadolibre.com.mx"


def _karten(h: str) -> list:
    karten = []
    for m in re.finditer(r'"polycard":\{', h):
        try:
            k, _ = json.JSONDecoder().raw_decode(h, m.end() - 1)
        except ValueError:
            continue
        karten.append(k)
    return karten


def suchen(melde=print, basis=BASIS, kuerzel=KUERZEL, land="MX"):
    funde, voll = {}, True
    for p in profile.aktive():
        von, bis = min(p.modelljahre), max(p.modelljahre)
        h = abrufen(f"{basis}/{profile.F('marke')}/{profile.F('modell')}/{von}-{bis}/")
        karten = _karten(h)
        if len({(k.get("metadata") or {}).get("id") for k in karten}) >= 48:
            voll = False   # mehr als eine Seite – Blättern ist nicht erlaubt
        for k in karten:
            fz = _umwandeln(k, kuerzel, land)
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {len(funde)} Anzeigen gelesen")
    if not voll:
        raise Teilergebnis("nur die erste Seite je Baujahrbereich", list(funde.values()))
    return list(funde.values())


def _umwandeln(k: dict, kuerzel=KUERZEL, land="MX"):
    meta = k.get("metadata") or {}
    teile = {c.get("type"): c.get(c.get("type")) or {} for c in k.get("components") or []}
    titel = (teile.get("title") or {}).get("text") or ""
    preis = ((teile.get("price") or {}).get("current_price") or {})
    texte = (teile.get("attributes_list") or {}).get("texts") or []
    jahr = next((int(x) for x in texte if re.fullmatch(r"(19|20)\d\d", x)), None)
    km = next((int(re.sub(r"\D", "", x)) for x in texte if x.endswith("Km")), None)
    bilder = ((k.get("pictures") or {}).get("pictures") or [])
    if not meta.get("id") or not titel:
        return None
    return fahrzeug_bauen(
        quelle=kuerzel, quell_id=meta["id"], titel=titel, link="https://" + (meta.get("url") or "").replace("\\u002F", "/"),
        land_code=land, preis=preis.get("value"), waehrung=preis.get("currency") or "MXN", km=km, modelljahr=jahr,
        ort=(teile.get("location") or {}).get("text") or "", modell=titel,
        fotos=[f"https://http2.mlstatic.com/D_{bilder[0]['id']}-O.jpg"] if bilder else [],
    )
