"""Seiten-Modul für KupujemProdajem (Serbien, größte Kleinanzeigen-Seite).

Freitextsuche nur in der Kategorie Automobili (categoryId=2013). Die Treffer stehen im
Datenblock __NEXT_DATA__ (search.lastSearchResult.ads), 30 je Seite, Blättern mit &page=2.
"""
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, jahr_aus_text, json_aus_skript, zahl_aus_text

NAME = "KupujemProdajem (Serbien)"
KUERZEL = "kupujemprodajem"
BASIS = "https://www.kupujemprodajem.com"
FREITEXT = True


def suchen(melde=print):
    funde, gelesen, gesamt = {}, 0, 0
    for wort in [profile.F("modell")]:   # Suchwörter (BMW: 535i …) setzt main.py nacheinander
        q = wort if profile.FAMILIE == "bmw5" else f"{profile.F('marke')} {wort}"
        for seite in range(1, 11):
            d = json_aus_skript(abrufen(f"{BASIS}/pretraga?" + urllib.parse.urlencode(
                {"keywords": q, "categoryId": 2013, **({"page": seite} if seite > 1 else {})})))
            r = d["props"]["initialReduxState"]["search"]["lastSearchResult"]
            anzeigen = r.get("ads") or []
            gesamt += r.get("total") or 0 if seite == 1 else 0
            gelesen += len(anzeigen)
            for a in anzeigen:
                fz = _umwandeln(a)
                if fz:
                    funde[fz.schluessel] = fz
            if not anzeigen or seite >= (r.get("pages") or 1):
                break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(a):
    if not a.get("is_car"):
        return None
    werte = {at.get("code"): " ".join(at.get("values") or []) for s in a.get("ad_attributes") or [] for at in s.get("attributes") or []}
    foto = a.get("photo_path1") or ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["ad_id"], titel=a.get("name") or "", link=BASIS + (a.get("ad_url") or ""),
        land_code="RS", preis=a.get("price") or None, waehrung=(a.get("currency") or "eur").upper(),
        km=zahl_aus_text(werte.get("carKm")), modelljahr=jahr_aus_text(werte.get("carManufactureYear")),
        ps=zahl_aus_text(werte.get("carPowerHp")), ort=a.get("location_name") or "",
        beschreibung=" · ".join(x for x in (werte.get("carCc"), a.get("car_fuel_type_name"), a.get("description_snippet_decoded")) if x),
        fotos=[BASIS + foto if foto.startswith("/") else foto] if foto else [], online_seit=a.get("posted"))
