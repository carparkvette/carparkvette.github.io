"""Seiten-Modul für eBay (eBay.de-Autos und eBay Motors USA) über die OFFIZIELLE eBay-Schnittstelle.

eBay sperrt normale Programm-Abrufe, bietet aber eine kostenlose, erlaubte
Schnittstelle ("Browse API") an. Dafür braucht man einen eigenen Schlüssel:
siehe ANLEITUNG.md, Abschnitt "eBay einrichten".

Der Schlüssel steht in der Datei  ebay_zugang.txt  im Programmordner:
    App-ID=...
    Cert-ID=...
Fehlt die Datei, wird eBay einfach übersprungen.
"""
import base64
import json
import os
import time
import urllib.parse

from .. import profile
from ..einstellungen import PROJEKT_ORDNER
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Uebersprungen, abrufen

NAME = "eBay (offizielle Schnittstelle)"
KUERZEL = "ebay"
FREITEXT = True   # bei BMW: Suche nach 535i und 540i
ZUGANG = PROJEKT_ORDNER / "ebay_zugang.txt"
# (Marktplatz, Kategorie "Autos", Land, Name)
MAERKTE = [
    ("EBAY_DE", "9801", "DE", "eBay.de"),
    ("EBAY_US", "6001", "US", "eBay Motors USA"),
]
ART = {"AUCTION": "Auktion", "FIXED_PRICE": "Sofort-Kaufen", "BEST_OFFER": "Preisvorschlag möglich",
       "CLASSIFIED_AD": "Kleinanzeige"}

_token = {"wert": "", "bis": 0.0}


def _zugang():
    # in der Cloud: aus den geheimen GitHub-Einstellungen (Secrets)
    app, cert = os.environ.get("EBAY_APP_ID", "").strip(), os.environ.get("EBAY_CERT_ID", "").strip()
    if app and cert:
        return app, cert
    if not ZUGANG.exists():
        raise Uebersprungen("kein eBay-Schlüssel (Datei ebay_zugang.txt fehlt – siehe ANLEITUNG.md)")
    werte = {}
    for zeile in ZUGANG.read_text(encoding="utf-8-sig").splitlines():
        if "=" in zeile:
            k, v = zeile.split("=", 1)
            werte[k.strip().lower()] = v.strip()
    app, cert = werte.get("app-id", ""), werte.get("cert-id", "")
    if not app or not cert or "..." in app:
        raise Uebersprungen("ebay_zugang.txt ist noch nicht ausgefüllt")
    return app, cert


def _token_holen() -> str:
    if _token["wert"] and time.time() < _token["bis"]:
        return _token["wert"]
    app, cert = _zugang()
    antwort = abrufen(
        "https://api.ebay.com/identity/v1/oauth2/token", pause=0,
        daten=urllib.parse.urlencode({"grant_type": "client_credentials",
                                      "scope": "https://api.ebay.com/oauth/api_scope"}).encode(),
        kopfzeilen={"Content-Type": "application/x-www-form-urlencoded",
                    "Authorization": "Basic " + base64.b64encode(f"{app}:{cert}".encode()).decode()})
    d = json.loads(antwort)
    if "access_token" not in d:
        raise SeitenFehler(f"eBay hat den Schlüssel abgelehnt: {d}")
    _token.update(wert=d["access_token"], bis=time.time() + int(d.get("expires_in", 7200)) - 120)
    return _token["wert"]


def suchen(melde=print):
    _zugang()  # früh abbrechen, wenn kein Schlüssel da ist
    funde = {}
    for markt, kategorie, land, name in MAERKTE:
        gelesen, gesamt, offset = 0, None, 0
        while offset < 2000:
            url = ("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(
                {"q": profile.F("modell"), "category_ids": kategorie, "limit": 200, "offset": offset}))
            d = json.loads(abrufen(url, kopfzeilen={
                "Authorization": "Bearer " + _token_holen(), "X-EBAY-C-MARKETPLACE-ID": markt,
                "Accept": "application/json"}))
            gesamt = d.get("total", 0)
            treffer = d.get("itemSummaries") or []
            gelesen += len(treffer)
            for t in treffer:
                fz = _umwandeln(t, land)
                if fz:
                    funde[fz.schluessel] = fz
            offset += 200
            if not treffer or offset >= gesamt:
                break
        melde(f"  {name}: {gelesen} von {gesamt} Corvette-Angeboten gelesen")
        if gesamt and gelesen < min(gesamt, 2000) * 0.9:
            raise SeitenFehler(f"{name}: nur {gelesen} von {gesamt} gelesen")
    return list(funde.values())


def _verkaeufer_art(t: dict) -> str:
    """Nur "Händler"/"Privat" – keine eBay-Benutzernamen speichern (eBay-Regel zur Kontolöschung)."""
    art = ((t.get("seller") or {}).get("sellerAccountType") or "").upper()
    return {"BUSINESS": "Händler", "INDIVIDUAL": "Privat"}.get(art, "")


def _umwandeln(t: dict, markt_land: str):
    preis = t.get("price") or t.get("currentBidPrice") or {}
    ort = t.get("itemLocation") or {}
    arten = [ART.get(a, a) for a in t.get("buyingOptions") or []]
    bilder = [b.get("imageUrl") for b in [t.get("image") or {}] + (t.get("additionalImages") or []) if b.get("imageUrl")]
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=t.get("itemId"), titel=t.get("title") or "",
        link=t.get("itemWebUrl") or "", land_code=ort.get("country") or markt_land,
        preis=float(preis["value"]) if preis.get("value") else None, waehrung=preis.get("currency") or "EUR",
        ort=", ".join(x for x in (ort.get("postalCode"), ort.get("city"), ort.get("stateOrProvince")) if x),
        plz=ort.get("postalCode") or "", beschreibung=t.get("shortDescription") or "",
        fotos=bilder, verkaeufer=_verkaeufer_art(t),
        art=" / ".join(arten) or "Festpreis",
        schaden="damaged" if "damage" in (t.get("condition") or "").lower() else "",
    )
