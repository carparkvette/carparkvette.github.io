"""Seiten-Modul für Bilhandel.dk (Dänemark, Händler- und Privatautos).

Trefferseite /brugte-biler/<marke>/<modell>, 12 Autos je Seite, Blättern mit /side-2.
Daten im Block __NEXT_DATA__ (initialState.srpReducer.searchData.items).
"""
from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, json_aus_skript

NAME = "Bilhandel (Dänemark)"
KUERZEL = "bilhandel"


def suchen(melde=print):
    basis = f"https://www.bilhandel.dk/brugte-biler/{profile.F('marke')}/{profile.F('modell')}"
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 31):
        try:
            d = json_aus_skript(abrufen(basis + (f"/side-{seite}" if seite > 1 else "")))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        sd = d["props"]["pageProps"]["initialState"]["srpReducer"]["searchData"]
        liste = sd.get("items") or []
        gesamt = sd.get("totalResults") or gesamt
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
    sysd, besitzer = a.get("systemData") or {}, a.get("owner") or {}
    bilder = a.get("images") or []
    foto = f"https://billeder.weblook.dk/photos/attachments/{bilder[0]['folderId']}/{bilder[0]['id']}.jpg?&height=576&width=768&mode=crop" if bilder else ""
    monat, jahr = a.get("monthOfRegistration"), a.get("yearOfRegistration")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("id"), titel=a.get("headLine") or "", link=a.get("url") or "", land_code="DK",
        preis=sysd.get("price"), waehrung="DKK", km=a.get("mileage"), modelljahr=a.get("yearOfManufacture"),
        erstzulassung=f"{monat}/{jahr}" if jahr else "", ps=a.get("horsepower"), getriebe=a.get("transmission") or "",
        modell=f"{a.get('make') or ''} {a.get('model') or ''}", beschreibung=f"{a.get('alternativeVariant') or ''} · {a.get('fueltype') or ''}",
        ort=besitzer.get("city") or "", plz=str(besitzer.get("zipCode") or ""), verkaeufer=besitzer.get("name") or "",
        fotos=[foto] if foto else [], online_seit=sysd.get("createdDate"))
