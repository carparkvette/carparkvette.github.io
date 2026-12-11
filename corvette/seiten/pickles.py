"""Seiten-Modul für Pickles (Australien – Auktionen und Festpreis, auch Unfallwagen).

/used/search/cars/<marke>/<modell> liefert die Fahrzeuge im Next.js-Datenstrom (self.__next_f).
Detailseiten (/used/details/...) werden nur verlinkt, nicht abgerufen.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, abrufen

NAME = "Pickles (Australien)"
KUERZEL = "pickles"
BASIS = "https://www.pickles.com.au"


def _feld(s, name, start, ende, rueckwaerts):
    muster = re.compile(rf'"{name}":("(?:[^"\\]|\\.)*"|-?[\d.]+|true|false|null)')
    treffer = list(muster.finditer(s, start, ende))
    if not treffer:
        return None
    return json.loads((treffer[-1] if rueckwaerts else treffer[0]).group(1))


def suchen(melde=print):
    h = abrufen(f"{BASIS}/used/search/cars/{profile.F('marke')}/{profile.F('modell')}")
    s = "".join(json.loads('"' + m.group(1) + '"') for m in re.finditer(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', h))
    pos = [m.start() for m in re.finditer(r'"stockNumber":"', s)]
    funde, nummern = {}, set()
    for i, p in enumerate(pos):
        vor, nach = (pos[i - 1] if i else max(0, p - 5000)), (pos[i + 1] - 3000 if i + 1 < len(pos) else p + 6000)
        nr = _feld(s, "stockNumber", p, p + 40, False)
        if nr in nummern:
            continue
        nummern.add(nr)
        fz = _umwandeln(nr, lambda n, r=True: _feld(s, n, vor, p, True) if r else _feld(s, n, p, max(nach, p + 200), False), s[p:max(nach, p + 200)])
        if fz:
            funde[fz.schluessel] = fz
    gesamt = re.search(r"<h1[^>]*>(\d+)\s", h)
    melde(f"  {len(nummern)} Fahrzeuge gelesen" + (f" von {gesamt.group(1)}" if gesamt else ""))
    if gesamt and int(gesamt.group(1)) > len(nummern):
        raise Teilergebnis("nur die erste Seite", list(funde.values()))
    return list(funde.values())


def _umwandeln(nr, f, nachher: str):
    if f("forSale") is False:
        return None
    jahr, marke, modell = f("year", False), f("make"), f("model")
    meilen = "Mls" in (f("odometerUnit") or "")
    bilder = re.findall(r'"cdnUrl":"([^"]+)"', nachher.split('"standardEquipments"')[0] + nachher[:20000].split('"eLotId"')[-1][:8000])
    preis = f("price") or f("highestBid") or None
    kurz = f("redbookDescription") or ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr, titel=f"{jahr or ''} {marke or ''} {modell or ''} {kurz}".strip(),
        link=f"{BASIS}/used/details/cars/{jahr}-{(marke or '').lower()}-{(modell or '').lower()}/{nr}".replace(" ", "-"),
        land_code="AU", preis=preis, waehrung="AUD", modelljahr=jahr,
        km=None if meilen else f("odometer"), meilen=f("odometer") if meilen else None,
        modell=f"{marke or ''} {modell or ''}", farbe=f("colour") or "",
        getriebe={"Automatic": "Automatik", "Manual": "Schaltgetriebe"}.get(f("transmission") or "", ""),
        fotos=list(dict.fromkeys(bilder))[:40], art="Auktion" if f("productBidEnd") else "",
        auktion_ende=f("productBidEnd") or "", verkaeufer="Pickles",
        beschreibung=f("description") or "",
    )
