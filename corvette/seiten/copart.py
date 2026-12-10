"""Seiten-Modul für Copart USA/Kanada (Auktionen für Unfall-/Versicherungsfahrzeuge).

Nutzt die Such-Schnittstelle, die auch die Copart-Webseite selbst verwendet
(/public/lots/search-results), gefiltert auf Corvette, Baujahr 1997–2004.
(Copart Deutschland/UK zeigen eine Captcha-Sperre – die umgehen wir nicht.)
"""
import json

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "Copart (USA)"
KUERZEL = "copart"
ADRESSE = "https://www.copart.com/public/lots/search-results"


def suchen(melde=print, basis="https://www.copart.com", kuerzel=KUERZEL):
    funde = {}
    for p in profile.aktive():
        if p.versicherungsauktionen:
            von, bis = p.such_jahre
            funde.update(_suchen(melde, basis, kuerzel, von, bis))
    return list(funde.values())


def _suchen(melde, basis, kuerzel, von, bis):
    funde, gesamt = {}, None
    for seite in range(10):
        anfrage = {"query": ["*"], "page": seite, "size": 100, "filter": {
            "MAKE": [f'lot_make_desc:"{profile.F("MARKE")}"'], "MODL": [f'lot_model_desc:"{profile.F("MODELL")}"'],
            "YEAR": [f"lot_year:[{von} TO {bis}]"]}}
        antwort = abrufen(basis + "/public/lots/search-results", daten=json.dumps(anfrage).encode(),
                          kopfzeilen={"Content-Type": "application/json", "Accept": "application/json"})
        try:
            ergebnis = json.loads(antwort)["data"]["results"]
        except (ValueError, KeyError, TypeError):
            raise SeitenFehler("Copart: unerwartete Antwort – gesperrt oder umgebaut?")
        gesamt = ergebnis.get("totalElements") or 0
        lose = ergebnis.get("content") or []
        for los in lose:
            fz = _umwandeln(los, basis, kuerzel)
            if fz:
                funde[fz.schluessel] = fz
        if not lose or (seite + 1) * 100 >= gesamt:
            break
    melde(f"  {gesamt} Corvettes {von}–{bis} bei Copart")
    return funde


def _termin(ms) -> str:
    """Copart liefert den Auktionstermin als Millisekunden seit 1970."""
    from datetime import datetime, timezone
    try:
        ms = float(ms)
    except (TypeError, ValueError):
        return ""
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat() if ms > 1e12 else ""


def _umwandeln(los: dict, basis: str, kuerzel: str):
    land = "CA" if (los.get("locCountry") or "").upper().startswith("CAN") else "US"
    lauf = los.get("orr") or 0
    echt = lauf > 10  # auch "NOT ACTUAL"/"EXEMPT" anzeigen – der Hinweis steht in der Beschreibung
    in_km = (los.get("odometerUOM") or "").upper() == "K"
    schaden = " / ".join(x for x in (los.get("dd"), los.get("sdd")) if x and x.upper() not in ("UNKNOWN",))
    papiere = los.get("td") or ""
    s = schaden.lower()
    if not s or s.startswith(("normal wear", "minor dent")):
        einstufung = ""
    elif any(w in s for w in ("mechanical", "electrical", "stripped", "missing")) and not any(
            w in s for w in ("front", "rear", "side", "roof", "hail", "water", "flood", "burn", "vandal", "roll", "all over")):
        einstufung = f"defekt (Auktion meldet: {schaden})"
    else:
        einstufung = f"damaged (Auktion meldet: {schaden})"
    if any(w in papiere.lower() for w in ("salvage", "junk", "parts only", "destruction", "non-repairable")):
        einstufung += f" salvage (Papiere: {papiere})"
    bild = los.get("tims") or ""
    sofort = los.get("bnp") or 0
    gebot = los.get("hb") or (los.get("dynamicLotDetails") or {}).get("currentBid") or 0
    beschreibung = " | ".join(x for x in (
        f"Schaden: {schaden}" if schaden else "", f"Papiere: {papiere}" if papiere else "",
        f"Zustand: {los.get('lcd')}" if los.get("lcd") else "",
        f"Wert vor Schaden (ACV): ${los['la']:,.0f}" if los.get("la") else "",
        f"Aktuelles Gebot: ${gebot:,.0f}" if gebot else "",
        f"Motor: {los.get('egn')}" if los.get("egn") else "",
        f"Tacho: {los.get('ord')}" if los.get("ord") else "",
        f"Schlüssel: {los.get('hk')}" if los.get("hk") else "") if x)
    return fahrzeug_bauen(
        quelle=kuerzel, quell_id=los.get("ln"), titel=" ".join((los.get("ld") or "").split()),
        link=f"{basis}/lot/{los.get('ln')}/{los.get('ldu') or ''}",
        land_code=land, preis=sofort or gebot or None, waehrung=los.get("cuc") or "USD",
        meilen=lauf if echt and not in_km else None, km=lauf if echt and in_km else None,
        ort=f"{(los.get('locCity') or '').title()}, {los.get('locState') or ''}".strip(", "),
        plz=(los.get("zip") or "").split(" ")[0], modelljahr=los.get("lcy"),
        modell=f"{profile.F('Marke')} {los.get('lm') or ''}", beschreibung=beschreibung,
        fotos=[bild.replace("_thb.", "_ful.")] if bild else [],
        verkaeufer="Copart-Auktion", vin="", lat=los.get("lat"), lon=los.get("long"),
        getriebe=(los.get("tsmn") or "").title(), farbe=(los.get("clr") or "").title(),
        hubraum=5.7 if "5.7" in (los.get("egn") or "") else None,
        art="Auktion (Sofortkauf)" if sofort else "Auktion (aktuelles Gebot)",
        auktion_ende=_termin(los.get("ad")),
        schaden=einstufung.strip(), clean_title=None,
    )
