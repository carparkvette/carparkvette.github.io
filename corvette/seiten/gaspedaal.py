"""Seiten-Modul für Gaspedaal.nl (Niederlande).

Gaspedaal sammelt die Autos von über 40 niederländischen Seiten (AutoTrack, ANWB,
Händlerseiten …). Die Suchseite enthält die Inserate in den Next.js-Daten
(Objekte, die mit "advertentieId" beginnen). Gesucht wird Baujahr 1996–2005,
die C5-Prüfung sortiert danach den Rest aus.
"""
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, flight_text, objekte_mit

NAME = "Gaspedaal.nl"
KUERZEL = "gaspedaal"
BASIS = "https://www.gaspedaal.nl/{marke}/{modell}?bmin={von}&bmax={bis}"

GETRIEBE = {"AUTOMATISCH": "Automatik", "HANDMATIG": "Schaltgetriebe"}
FARBEN = {"ZWART": "Schwarz", "ROOD": "Rot", "WIT": "Weiß", "ZILVER": "Silber", "GRIJS": "Grau",
          "BLAUW": "Blau", "GEEL": "Gelb", "GROEN": "Grün", "ORANJE": "Orange", "PAARS": "Lila",
          "BEIGE": "Beige", "GOUD": "Gold", "BRUIN": "Braun"}
KAROSSERIE = {"CABRIOLET": "Cabrio", "COUPE": "Coupé"}


def suchen(melde=print):
    alle = {}
    for p in profile.aktive():
        von, bis = p.such_jahre
        alle.update(_suchen(melde, von - 1, bis + 1))
    return [fz for fz in alle.values() if fz]


def _suchen(melde, von, bis):
    funde, gesamt = {}, None
    for seite in range(1, 15):
        html = abrufen(BASIS.format(marke=profile.F('marke'), modell=profile.F('modell'), von=von, bis=bis) + (f"&page={seite}" if seite > 1 else ""))
        text = flight_text(html)
        if not text:
            raise SeitenFehler("Gaspedaal: keine Daten im Seitencode – wurde die Seite umgebaut?")
        if gesamt is None:
            # Gesamtzahl = Summe der Filter "BTW verrekenbaar" + "Marge"
            m = re.search(r'"btwVerrekenbaar":\[(.*?)\]', text)
            gesamt = sum(int(x) for x in re.findall(r'"count":(\d+)', m.group(1))) if m else None
        neu = 0
        for o in objekte_mit(text, "advertentieId"):
            if str(o["advertentieId"]) in funde:
                continue
            fz = _umwandeln(o)
            funde[str(o["advertentieId"])] = fz
            neu += 1
        if not neu or (gesamt is not None and len(funde) >= gesamt):
            break
    melde(f"  {len(funde)} von {gesamt if gesamt is not None else '?'} Anzeigen (Baujahr {von}–{bis}) gelesen")
    return funde


def _umwandeln(o: dict):
    auto = o.get("autogegevens") or {}
    allg, gesch, motor = (x if isinstance(x, dict) else {} for x in (auto.get("algemeen"), auto.get("geschiedenis"), auto.get("motor")))
    anb = (o.get("aanbieder") or {}).get("aanbiedergegevens") or {}
    portale = o.get("portalen") or []
    foto = (o.get("gpFotos") or {}).get("fotoGroot") or ""
    # das Foto-Original steckt im Parameter source=…
    m = re.search(r"[?&]source=(https?://.+)$", foto)
    if m:
        foto = re.sub(r"/cdn-cgi/image/width=\d+/", "/", m.group(1))
    kw = _zahl(motor.get("vermogenKw"))
    titel = " ".join(x for x in (profile.F("Marke"), allg.get("modelnaam"), allg.get("uitvoering"),
                                KAROSSERIE.get(allg.get("carrosserievorm"), "")) if x)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=o["advertentieId"], titel=titel,
        link=portale[0]["klikUrl"] if portale else f"https://www.gaspedaal.nl/{profile.F('marke')}/{profile.F('modell')}",
        land_code="NL", preis=(o.get("prijs") or {}).get("totaalInclusiefBtw"), waehrung="EUR",
        km=gesch.get("kilometerstand"), ort=anb.get("plaatsnaam") or "",
        erstzulassung=str(gesch.get("bouwjaar") or ""),
        modell=f"{allg.get('merknaam', '')} {allg.get('modelnaam', '')}",
        fotos=[foto] if foto else [],
        verkaeufer=anb.get("naamsvermelding") or "",
        ps=round(kw * 1.36) if kw else None,
        hubraum=_hubraum(motor.get("motorinhoud")),
        getriebe=GETRIEBE.get(allg.get("transmissietype"), ""),
        farbe=FARBEN.get(allg.get("kleur"), (allg.get("kleur") or "").title()),
        beschreibung="Angeboten auf: " + ", ".join(p.get("portaalBeschrijving", "") for p in portale),
    )


def _zahl(w):
    """Zahl aus Wert, Text ("5000") oder Liste ([310, 330]) – sonst None."""
    if isinstance(w, list):
        w = w[0] if w else None
    try:
        return float(str(w).replace(",", ".")) if w not in (None, "") else None
    except ValueError:
        return None


def _hubraum(w):
    z = _zahl(w)
    return round(z / 1000, 1) if z and z > 100 else (round(z, 1) if z else None)
