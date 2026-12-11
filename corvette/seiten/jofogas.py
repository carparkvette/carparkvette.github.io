"""Seiten-Modul für Jófogás (Ungarn, Kleinanzeigen – Rubrik Auto).

Freitextsuche /magyarorszag/auto?q=…; Treffer im Datenblock __NEXT_DATA__ (pageProps.adList),
36 je Seite, Blättern mit &o=2. Preise in Forint.
"""
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, json_aus_skript, zahl_aus_text

NAME = "Jófogás (Ungarn)"
KUERZEL = "jofogas"
FREITEXT = True


def suchen(melde=print):
    funde, gelesen, gesamt = {}, 0, 0
    for wort in [profile.F("modell")]:   # Suchwörter (BMW: 535i …) setzt main.py nacheinander
        q = wort if profile.FAMILIE == "bmw5" else f"{profile.F('marke')} {wort}"
        for seite in range(1, 11):
            d = json_aus_skript(abrufen("https://www.jofogas.hu/magyarorszag/auto?" + urllib.parse.urlencode(
                {"q": q, **({"o": seite} if seite > 1 else {})})))
            al = d["props"]["pageProps"].get("adList") or {}
            anzeigen = al.get("ads") or []
            if seite == 1:
                gesamt += al.get("search_total") or 0
            gelesen += len(anzeigen)
            for a in anzeigen:
                fz = _umwandeln(a)
                if fz:
                    funde[fz.schluessel] = fz
            if not anzeigen or seite >= ((al.get("pager") or {}).get("last_page") or 1):
                break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(a):
    p = {x.get("key"): (x.get("values") or [{}])[0].get("label") for x in a.get("parameters") or []}
    bilder = a.get("images") or []
    bild = bilder[0] if bilder else ""
    if isinstance(bild, dict):
        bild = bild.get("url") or bild.get("big") or next((v for v in bild.values() if isinstance(v, str) and v.startswith("http")), "")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("list_id"), titel=a.get("subject") or "", link=a.get("url") or "",
        land_code="HU", preis=(a.get("price") or {}).get("value"), waehrung="HUF",
        km=zahl_aus_text(p.get("mileage") or p.get("km")), modelljahr=zahl_aus_text(p.get("regdate")),
        ps=zahl_aus_text(p.get("power") or p.get("performance")), ort=p.get("city") or "", plz=p.get("zipcode") or "",
        beschreibung=" · ".join(f"{k}: {v}" for k, v in p.items() if v and k not in ("zipcode", "city"))[:1500] + " " + (a.get("body") or "")[:2000],
        fotos=[bild] if bild else [], verkaeufer=a.get("company_name") or "", online_seit=a.get("list_time"))
