"""Seiten-Modul für IAAI (USA, Auktionen für Unfall-/Versicherungsfahrzeuge).

Die Trefferliste zeigt höchstens 100 Fahrzeuge; weiterblättern geht nur per JavaScript.
Darum suchen wir jedes C5-Baujahr einzeln ("1997 corvette" ... "2004 corvette") –
so bleibt jede Suche klein und vollständig.

Pro Fahrzeug: Schaden (Primary/Secondary Damage), Papiere (Clear/Salvage ...),
Meilen, Motor, Standort (Filiale), Auktionstermin, ggf. "Buy Now"-Preis und
ACV (geschätzter Wert vor dem Schaden).
"""
import html as html_lib
import re

from ..c5 import SICHER
from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "IAAI"
KUERZEL = "iaai"
BASIS = "https://www.iaai.com"


def suchen(melde=print):
    funde = {}
    jahre = sorted({j for p in profile.aktive() if p.versicherungsauktionen for j in p.modelljahre})
    # Mustang: nur V8-Versionen suchen (sonst über 100 Treffer pro Jahr durch V6/EcoBoost)
    begriffe = ["corvette"] if profile.F("modell") == "corvette" else ["mustang+gt", "mustang+shelby", "mustang+boss"]
    for jahr, begriff in [(j, b) for j in jahre for b in begriffe]:
        html = abrufen(f"{BASIS}/Search?Keyword={jahr}+{begriff}", zeitlimit=180)
        m = re.search(r'id="ResultCount"[^>]*value="(\d+)"', html)
        if not m:
            raise SeitenFehler("IAAI: Trefferzahl nicht gefunden – Seite umgebaut oder gesperrt?")
        gesamt = int(m.group(1))
        zeilen = html.split('class="table-row table-row-border"')[1:]
        if gesamt > len(zeilen):
            raise SeitenFehler(f"IAAI {jahr} {begriff}: {gesamt} Treffer, aber nur {len(zeilen)} lesbar")
        for z in zeilen:
            fz = _umwandeln(z, jahr)
            if fz:
                funde[fz.schluessel] = fz
        melde(f"    {jahr}: {gesamt} Treffer")
    return list(funde.values())


def _wert(z: str, name: str) -> str:
    m = re.search(rf'title="{re.escape(name)}:?\s*([^"]*)"', z)
    return html_lib.unescape(m.group(1)).strip() if m else ""


ZEITZONEN = {"EST": -5, "EDT": -4, "CST": -6, "CDT": -5, "MST": -7, "MDT": -6, "PST": -8, "PDT": -7,
             "AKST": -9, "AKDT": -8, "HST": -10, "AST": -4, "ADT": -3, "NST": -3.5, "NDT": -2.5}


def _termin(text: str) -> str:
    """"Mon Dec 14, 10:30am CST" -> ISO-Zeit in UTC ("" bei "Auction Not Assigned")."""
    from datetime import datetime, timedelta, timezone
    m = re.search(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{1,2}):(\d\d)\s*([ap]m)\s*([A-Z]{2,4})", text or "")
    if not m or m.group(6) not in ZEITZONEN:
        return ""
    monate = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    if m.group(1) not in monate:
        return ""
    stunde = int(m.group(3)) % 12 + (12 if m.group(5) == "pm" else 0)
    zone = timezone(timedelta(hours=ZEITZONEN[m.group(6)]))
    heute = datetime.now(zone)
    zeit = datetime(heute.year, monate.index(m.group(1)) + 1, int(m.group(2)), stunde, int(m.group(4)), tzinfo=zone)
    if zeit < heute - timedelta(days=60):  # Termin im Januar, wir sind noch im Dezember
        zeit = zeit.replace(year=heute.year + 1)
    return zeit.astimezone(timezone.utc).isoformat()


def _umwandeln(z: str, jahr: int):
    kopf = re.search(r'<h4[^>]*><a href="(/VehicleDetail/([^"]+))"[^>]*>([^<]+)</a>', z)
    if not kopf:
        return None
    pfad, iid, titel = kopf.group(1), kopf.group(2), " ".join(kopf.group(3).split())
    if not titel.startswith(str(jahr)):  # Stichwortsuche findet manchmal anderes
        return None
    meilen = _wert(z, "Odometer")
    papiere = _wert(z, "Title/Sale Doc")
    schaden = ", ".join(x for x in (_wert(z, "Primary Damage"), _wert(z, "Secondary Damage")) if x)
    filiale = re.search(r'aria-label="Branch Name">([^<]+)<', z)
    sofort = re.search(r"Buy Now \$([\d,]+)", z)
    acv = _wert(z, "ACV")
    termin = re.search(r'data-list__value--action">([^<]+)<', z)
    motor = _wert(z, "Engine")
    status = re.search(r'<span>(Run &amp; Drive|Stationary|Starts|Engine Start Program|[A-Z][a-z]+ ?[A-Za-z &;]*)</span>', z)
    teile = [f"Schaden: {schaden}" if schaden else "", f"Papiere: {papiere}" if papiere else "",
             f"Zustand: {html_lib.unescape(status.group(1))}" if status else "",
             f"Airbags: {_wert(z, 'Airbags')}" if _wert(z, "Airbags") else "",
             f"Schlüssel: {_wert(z, 'Key ')}" if _wert(z, "Key ") else "",
             f"Wert vor Schaden (ACV): {acv}" if acv else "",
             f"Auktion: {termin.group(1).strip()}" if termin else ""]
    bild = re.search(r'data-src="(https://vis\.iaai\.com/resizer\?imageKeys=[^"&]+)', z)
    # Meilen unter 10 bedeutet bei IAAI "Tacho unbekannt/befreit" – nicht als echten Wert nehmen
    meilen_zahl = int(re.sub(r"\D", "", meilen)) if re.search(r"\d", meilen) else None
    if meilen_zahl is not None and meilen_zahl < 10:
        meilen_zahl = None
    # Schadensangabe der Auktion in eine eindeutige Einstufung übersetzen
    s = schaden.lower()
    if not s or s.startswith(("normal wear", "none", "minor dent")):
        einstufung = ""
    elif re.search(r"mechanical|electrical|engine|transmission|missing|stripped", s) and not \
            re.search(r"front|rear|side|roof|top|hail|flood|water|burn|fire|vandal|roll|all over|undercarriage", s):
        einstufung = f"defekt (Auktion meldet: {schaden})"
    else:
        einstufung = f"damaged (Auktion meldet: {schaden})"
    if papiere and re.search(r"salvage|junk|parts only|certificate of destruction|non-repairable", papiere, re.I):
        einstufung += f" salvage (Papiere: {papiere})"
    kanada = "Canada" in _wert(z, "Market")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=iid, titel=titel, link=BASIS + pfad, land_code="CA" if kanada else "US",
        preis=int(sofort.group(1).replace(",", "")) if sofort else None, waehrung="CAD" if kanada else "USD",
        meilen=None if "km" in meilen.lower() else meilen_zahl,
        km=meilen_zahl if "km" in meilen.lower() else None,
        ort=filiale.group(1).strip() if filiale else "", modelljahr=jahr,
        modell=profile.F("voll"), beschreibung=" | ".join(t for t in teile if t) + f" | Motor: {motor}",
        fotos=[html_lib.unescape(bild.group(1)) + "&width=1024&height=768"] if bild else [],
        verkaeufer="IAAI-Auktion", farbe=_wert(z, "Exterior Color"),
        getriebe=_wert(z, "Transmission"), hubraum=5.7 if "5.7" in motor else None,
        art="Auktion (Sofortkauf)" if sofort else "Auktion",
        auktion_ende=_termin(termin.group(1)) if termin else "",
        schaden=einstufung.strip(),
        clean_title=papiere.lower().startswith("clear") if papiere else None,
    )
