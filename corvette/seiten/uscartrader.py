"""Seiten-Modul für uscar-trader.com (Händlerangebote aus USA und Kanada).

So funktioniert die Seite:
- Suchadresse: /de/car/list/?make=Chevrolet&model=Corvette&year_from=1997&year_to=2004 ...
- Jede Ergebnisseite enthält im Seitencode eine versteckte Datenliste ("cars")
  mit allen Details: Preis, Meilen, Händler/Standort, Fotos, Beschreibung.
- "negotiated=false" ist wichtig, sonst fehlen Autos ohne Preisangabe.
"""
import json
import re
import urllib.parse

from .. import profile
from .baukasten import bmw_variante, mustang_variante, s4s5_variante, s6_variante
from ..c5 import vin_im_text
from ..fahrzeug import Fahrzeug
from ..waehrung import in_euro
from ..zustand import bestimme_zustand
from .werkzeug import SeitenFehler, abrufen

NAME = "USCar Trader"
KUERZEL = "uscartrader"
BASIS = "https://www.uscar-trader.com"
PRO_SEITE = 50
LAENDER = {"us": "USA", "ca": "Kanada"}
MAX_SEITEN = 200  # Sicherheitsgrenze gegen Endlosschleifen
GRENZE = 1450  # die Seite zeigt höchstens 1.500 Treffer je Suche


def suchen(melde=print) -> list[Fahrzeug]:
    """Holt ALLE Angebote der aktiven Suchen. Wirft SeitenFehler, wenn etwas unvollständig blieb.
    Die Seite zeigt höchstens 1.500 Treffer je Suche: Ist ein Jahresbereich größer,
    wird er in einzelne Jahre aufgeteilt."""
    gefunden: dict[str, Fahrzeug] = {}
    aufgaben = [(p.such_jahre[0], p.such_jahre[1], l) for p in profile.aktive() for l in LAENDER.items()]
    while aufgaben:
        von, bis, (land_code, land_name) = aufgaben.pop(0)
        erwartet = None
        gelesen = 0
        for seite in range(1, MAX_SEITEN + 1):
            html = abrufen(_such_adresse(land_code, seite, von, bis))
            autos, gesamt, links = _lies_ergebnisseite(html)
            if erwartet is None:
                erwartet = gesamt
                bereich = f"{von}" if von == bis else f"{von}–{bis}"
                melde(f"  {land_name} {bereich}: laut Seite {gesamt if gesamt is not None else '?'} Treffer")
                if bis > von:
                    # Die Seite liefert bei Bereichs- und Einzeljahr-Suche leicht unterschiedliche
                    # Inserate – darum immer zusätzlich jedes Jahr einzeln (doppelte zählen einmal)
                    aufgaben[:0] = [(j, j, (land_code, land_name)) for j in range(von, bis + 1)]
                if gesamt and gesamt > GRENZE and bis > von:
                    break
            gelesen += len(autos)
            for roh in autos:
                fz = _umwandeln(roh, links)
                if fz:
                    gefunden[fz.schluessel] = fz
            if len(autos) < PRO_SEITE:
                break
        if erwartet and erwartet > GRENZE and bis > von:
            continue  # wurde aufgeteilt
        # Vollständigkeits-Kontrolle: deutlich weniger gelesen als angekündigt = Fehler
        if erwartet and gelesen < min(erwartet, GRENZE) * 0.9:
            raise SeitenFehler(f"{land_name} {von}–{bis}: nur {gelesen} von {erwartet} Inseraten gelesen")
    return list(gefunden.values())


def _such_adresse(land: str, seite: int, von: int, bis: int) -> str:
    parameter = {
        "make": profile.F("Marke"), "model": profile.F("Modell"),
        "year_from": von, "year_to": bis,
        "country": land, "negotiated": "false",
        "show": PRO_SEITE, "page": seite, "sort": "new_first",
    }
    return f"{BASIS}/de/car/list/?" + urllib.parse.urlencode(parameter)


def _lies_ergebnisseite(html: str):
    """Packt die versteckten Daten aus dem Seitencode aus."""
    stuecke = re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', html)
    daten = "".join(json.loads('"' + s + '"') for s in stuecke)
    if not daten:
        raise SeitenFehler("Seitenaufbau unbekannt – wurde uscar-trader.com umgebaut?")

    autos = []
    leser = json.JSONDecoder()
    for m in re.finditer(r'"cars":\[', daten):
        try:
            liste, _ = leser.raw_decode(daten, m.end() - 1)
        except json.JSONDecodeError:
            continue
        if isinstance(liste, list) and len(liste) > len(autos):
            autos = [a for a in liste if isinstance(a, dict)]

    text = re.sub(r"<[^>]+>", " ", html)
    m = re.search(r"Filterergebnisse\s+([\d.]+)\s+Ergebnisse", text)
    gesamt = int(m.group(1).replace(".", "")) if m else None

    # Links zu den Detailseiten (id -> Pfad)
    links = dict(re.findall(r'<div id="([^"]+)" class="[^"]*_car"><a [^>]*href="(/de/car/[^"]+)"', html))
    return autos, gesamt, links


def _umwandeln(c: dict, links: dict) -> Fahrzeug | None:
    if not c.get("id"):
        return None
    build = c.get("build") or {}
    haendler = c.get("dealer") or c.get("mc_dealership") or {}
    extra = c.get("extra") or {}
    land_code = (haendler.get("country") or "US").upper()

    titel = urllib.parse.unquote(c.get("heading") or "").strip()
    titel = re.sub(r"^(Used|Pre-Owned)\s+", "", titel, flags=re.I)
    titel = re.sub(r"\s*\|\s*\|\s*", " · ", titel).strip(" -|·")

    vin = (c.get("vin") or vin_im_text(titel)).upper()
    baujahr = build.get("year") or _jahr_aus_text(titel)

    preis = c.get("price") or None
    waehrung = "CAD" if land_code == "CA" else "USD"
    miles = c.get("miles")
    km = round(miles * 1.609344) if miles else None

    beschreibung = (extra.get("seller_comments") or "").split("window.__CF$")[0].strip()

    trim = (build.get("trim") or "").strip()
    profil, sicherheit, c5_grund = profile.erkennen(titel=f"{titel} {trim}", vin=vin, modelljahr=baujahr)
    if profil is None:
        return None

    zustand, grund = bestimme_zustand(f"{titel}\n{beschreibung}", c.get("carfax_clean_title"))
    if zustand in profil.ohne_zustaende:
        return None
    if trim and trim.upper() not in titel.upper():
        titel = f"{titel} {trim}"

    pfad = links.get(c["id"]) or f"/de/car/{c['id']}/"
    ort = ", ".join(x for x in (haendler.get("city"), haendler.get("state")) if x)
    verkaeufer = haendler.get("name") or (c.get("mc_dealership") or {}).get("name") or ""
    if c.get("seller_type") == "private":
        verkaeufer = (verkaeufer + " (privat)").strip()

    return Fahrzeug(
        quelle=KUERZEL, quell_id=c["id"], titel=titel or f"{baujahr} {profile.F('voll')}",
        link=BASIS + pfad, baujahr=baujahr, preis=preis, waehrung=waehrung,
        preis_eur=in_euro(preis, waehrung), lat=_zahl(haendler.get("latitude")),
        lon=_zahl(haendler.get("longitude")), plz=haendler.get("zip") or "",
        km=km, land=LAENDER.get(land_code.lower(), land_code), standort=ort,
        verkaeufer=verkaeufer, zustand=zustand, zustand_details=grund, vin=vin,
        variante=mustang_variante(f"{titel} {trim} {beschreibung[:800]}") if profil.id == "s197"
        else __import__("corvette.s550", fromlist=["variante"]).variante(f"{titel} {trim} {beschreibung[:800]}") if profil.id == "s550"
        else bmw_variante(f"{titel} {trim} {build.get('body_type') or ''}") if profil.familie == "bmw5"
        else s6_variante(f"{titel} {trim} {build.get('body_type') or ''}") if profil.familie in ("audis6", "audis7")
        else s4s5_variante(f"{titel} {trim} {build.get('body_type') or ''} {build.get('engine') or ''}", profil.id) if profil.familie in ("audis4", "audis5")
        else _variante(titel, build), farbe=c.get("base_ext_color") or c.get("exterior_color") or "",
        getriebe={"Automatic": "Automatik", "Manual": "Schaltgetriebe"}.get(build.get("transmission"), build.get("transmission") or ""),
        beschreibung=beschreibung, fotos=_fotos(c), haendler_link=c.get("vdp_url") or "",
        c5_sicherheit=sicherheit, c5_grund=c5_grund, profil=profil.id,
    )


def _zahl(wert) -> float | None:
    try:
        return float(wert)
    except (TypeError, ValueError):
        return None


def _jahr_aus_text(text: str) -> int | None:
    m = re.search(r"\b(19[89]\d|20[0-2]\d)\b", text)
    return int(m.group(1)) if m else None


def _variante(titel: str, build: dict) -> str:
    alles = f"{titel} {build.get('trim', '')} {build.get('version', '')} {build.get('body_type', '')}".lower()
    from .baukasten import ist_z06
    if ist_z06(f"{titel} {build.get('trim', '')}") and not re.search(r"\b20(1[5-9])\b", titel) and "conv" not in alles:
        return "Z06"
    if "convertible" in alles or "conv" in alles or "cabrio" in alles:
        return "Cabrio"
    if "hardtop" in alles or "fixed roof" in alles:
        return "Hardtop"
    return "Coupé (Targa)"


def _fotos(c: dict) -> list[str]:
    """Fotos ohne doppelte Vorschaubilder (gleicher Dateiname in kleinerer Größe)."""
    ergebnis, gesehen = [], set()
    for url in (c.get("media") or {}).get("photo_links") or []:
        # WordPress-Vorschaubild "bild-167x119.jpg" -> Original "bild.jpg"
        url = re.sub(r"-(?:[1-4]\d\d|\d\d)x\d+(\.(?:jpe?g|png|webp))$", r"\1", url, flags=re.I)
        name = url.rsplit("/", 1)[-1].split("?")[0]
        if name not in gesehen:
            gesehen.add(name)
            ergebnis.append(url)
    return ergebnis
