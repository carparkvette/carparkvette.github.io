"""Seiten-Modul für coches.com (Spanien, vor allem Händlerautos) – nicht zu verwechseln mit coches.net.

Trefferseite /coches-segunda-mano/<marke>-<modell>.htm, 20 Autos je Seite (?page=2).
Daten im Block __NEXT_DATA__ (pageProps.classifieds.classifiedList).
Audi S4/S5/S6 führt die Seite nur als Ausstattung von A4/A5/A6 (tausende Autos) – darum ohne Audi.
"""
from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Uebersprungen, abrufen, json_aus_skript

NAME = "coches.com (Spanien)"
KUERZEL = "cochescom"
SLUG = {"corvette": "chevrolet-corvette", "mustang": "ford-mustang", "bmw5": "bmw-serie-5"}


def suchen(melde=print):
    slug = SLUG.get(profile.FAMILIE)
    if not slug:
        raise Uebersprungen("coches.com: S-Modelle nicht getrennt suchbar")
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 21):
        try:
            d = json_aus_skript(abrufen(f"https://www.coches.com/coches-segunda-mano/{slug}.htm" + (f"?page={seite}" if seite > 1 else "")))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        c = d["props"]["pageProps"].get("classifieds") or {}
        liste = c.get("classifiedList") or []
        gesamt = c.get("total") or gesamt
        gelesen += len(liste)
        for a in liste:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        if not liste or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(a):
    reg = a.get("registration") or {}
    marke, modell, version = ((a.get(k) or {}).get("name") or "" for k in ("make", "model", "version"))
    link = (f"https://www.coches.com/coches-segunda-mano/ocasion-{marke}-{modell}.htm?id={a.get('visibleId')}").lower().replace(" ", "-")
    km = (a.get("mileage") or {}).get("amount")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("id"), titel=f"{marke.title()} {modell} {version}".strip(), link=link,
        land_code="ES", preis=(a.get("price") or {}).get("amount"), waehrung=(a.get("price") or {}).get("currency") or "EUR",
        km=km, erstzulassung=f"{reg.get('month')}/{reg.get('year')}" if reg.get("year") else "", modelljahr=None,
        ps=(a.get("engine") or {}).get("powerCv"), ort=(a.get("currentProvince") or {}).get("name") or "",
        getriebe=(a.get("transmission") or {}).get("name") or "", farbe=(a.get("color") or {}).get("name") or "",
        beschreibung=f"{version} · {(a.get('fuel') or {}).get('name') or ''}", vin=reg.get("vin") or "",
        fotos=[a["image"]] if a.get("image") else [], verkaeufer=(a.get("dealer") or {}).get("name") or "",
        online_seit=a.get("createdAt"))
