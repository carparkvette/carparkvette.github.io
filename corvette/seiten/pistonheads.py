"""Seiten-Modul für PistonHeads (Großbritannien – größte Enthusiasten-Börse).

Die Modellseite /buy/<marke>/<modell> enthält die ersten 16 Anzeigen im Next.js-Datenblock
(__APOLLO_STATE__). Weitere Seiten lädt die Seite nur über /api/ nach – das ist in robots.txt
gesperrt. Deshalb liefern wir ein Teilergebnis (nie "nicht mehr online" daraus ableiten);
durch den 30-Minuten-Takt werden neue Inserate trotzdem schnell erfasst.
"""
from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import Teilergebnis, abrufen, json_aus_skript

NAME = "PistonHeads (UK)"
KUERZEL = "pistonheads"
BASIS = "https://www.pistonheads.com"


def suchen(melde=print):
    url = f"{BASIS}/buy/{profile.F('marke')}/{profile.F('modell')}"
    ap = json_aus_skript(abrufen(url))["props"]["pageProps"]["__APOLLO_STATE__"]
    verkaeufer = {k: v for k, v in ap.items() if k.startswith("Seller:")}
    liste = [v for k, v in ap.items() if k.startswith(("Advert:", "FeaturedAdvert:"))]
    funde = {}
    for a in liste:
        fz = _umwandeln(a, verkaeufer)
        if fz:
            funde[fz.schluessel] = fz
    melde(f"  {len(liste)} Anzeigen gelesen (nur die erste Seite ist erlaubt abrufbar)")
    raise Teilergebnis("PistonHeads: nur die ersten Anzeigen", list(funde.values()))


def _umwandeln(a: dict, verkaeufer: dict):
    if not a.get("id") or not a.get("url") or a.get("isPriceOnApplication"):
        return None
    s = a.get("specificationData") or {}
    v = verkaeufer.get(((a.get("seller") or {}).get("__ref")) or "", {})
    ccm = s.get("engineSize")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=a.get("headline") or "", link=a["url"], land_code="GB",
        preis=a.get("price"), waehrung=a.get("currencyCode") or "GBP",
        meilen=s.get("mileage"), modelljahr=a.get("year"),
        modell=f"{a.get('makeAnalyticsName', '')} {a.get('modelAnalyticsName', '')}",
        beschreibung=f"Rechtslenker (UK) · {a.get('shortDescription') or ''} · {s.get('fuelType') or ''} · {s.get('colour') or ''}",
        fotos=(a.get("fullSizeImageUrls") or [])[:12], ps=s.get("enginePower"),
        hubraum=round(ccm / 1000, 1) if ccm else None,
        verkaeufer=v.get("name") or ("Händler" if v.get("type") == "Trade" else ""),
        ort=v.get("town") or v.get("location") or "",
        getriebe={"Auto": "Automatik", "Manual": "Schaltgetriebe"}.get(s.get("transmissionType"), ""),
    )
