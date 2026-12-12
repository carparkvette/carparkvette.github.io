"""Fahrgestellnummer-Check über die kostenlose Datenbank der US-Verkehrsbehörde NHTSA.

- Entschlüsselt jede VIN (Modelljahr, Motor, Karosserie, Werk) – einmal pro VIN, dann gespeichert.
- Holt die Rückrufe (Recalls) für Corvettes je Modelljahr – einmal im Monat aktualisiert.
Es werden nur die Fahrgestellnummern aus den Inseraten gesendet, keine persönlichen Daten.
"""
import json
import sqlite3
import re
import urllib.parse
from datetime import datetime, timedelta

from .seiten.werkzeug import PROGRAMM_KENNUNG, abrufen

VIN_ADRESSE = "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVINValuesBatch/"
RUECKRUF_ADRESSE = "https://api.nhtsa.gov/recalls/recallsByVehicle?make={marke}&model={modell}&modelYear={jahr}"
FELDER = ("ModelYear", "Make", "Model", "Trim", "Series", "BodyClass", "DisplacementL", "EngineModel",
          "PlantCity", "ErrorCode")


def _tabellen(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS vin_info (vin TEXT PRIMARY KEY, daten TEXT, abgerufen TEXT);
        CREATE TABLE IF NOT EXISTS rueckrufe (jahr INTEGER PRIMARY KEY, daten TEXT, abgerufen TEXT);
    """)


def gueltig(v) -> str:
    v = (v or "").strip().upper()
    return v if re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", v) else ""


def ergaenzen(db):
    """Fragt neue VINs und (monatlich) die Rückrufe ab."""
    _tabellen(db)
    # VINs ohne "Trim" (ältere Abfragen) werden einmal neu abgefragt – daraus kommt z. B. das Z06-Paket 3LZ
    bekannt = {z[0] for z in db.execute("SELECT vin, daten FROM vin_info") if '"Trim"' in z[1]}
    offen = sorted({gueltig(z[0]) for z in db.execute("SELECT vin FROM fahrzeuge WHERE online=1")} - bekannt - {""})
    if offen:
        print(f"\nPrüfe {len(offen)} neue Fahrgestellnummern bei der US-Behörde NHTSA ...")
    for i in range(0, len(offen), 50):
        stapel = offen[i:i + 50]
        try:
            antwort = json.loads(abrufen(
                VIN_ADRESSE, daten=urllib.parse.urlencode({"format": "json", "data": ";".join(stapel)}).encode(),
                kennung=PROGRAMM_KENNUNG, kopfzeilen={"Content-Type": "application/x-www-form-urlencoded"},
                versuche=2, zeitlimit=20, pause=1))
        except Exception as f:  # noqa: BLE001
            print(f"  VIN-Abfrage ging nicht: {f}")
            break
        for e in antwort.get("Results", []):
            daten = {k: (e.get(k) or "").strip() for k in FELDER}
            db.execute("INSERT OR REPLACE INTO vin_info VALUES (?,?,?)",
                       (e.get("VIN", "").upper(), json.dumps(daten), datetime.now().isoformat(timespec="seconds")))
        db.commit()
    grenze = (datetime.now() - timedelta(days=30)).isoformat()
    from . import profile
    # Schlüssel: Jahr (Corvette) bzw. "mustang:2012" (andere Familien)
    # US-Rückrufe gibt es nur für die US-Autos (Corvette, Mustang) – BMW/Audi-Rückrufe in Europa laufen anders
    for fam, jahr in sorted({(p.familie, j) for p in profile.aktive() for j in p.modelljahre if p.familie in ("corvette", "mustang")}):
        schl = jahr if fam == "corvette" else f"{fam}:{jahr}"
        marke, modell = profile.FAMILIEN[fam]["marke"], profile.FAMILIEN[fam]["modell"]
        z = db.execute("SELECT abgerufen FROM rueckrufe WHERE jahr=?", (schl,)).fetchone()
        if z and z[0] > grenze:
            continue
        try:
            antwort = json.loads(abrufen(RUECKRUF_ADRESSE.format(marke=marke, modell=modell, jahr=jahr), kennung=PROGRAMM_KENNUNG,
                                         versuche=2, zeitlimit=20, pause=1))
        except Exception as f:  # noqa: BLE001
            print(f"  Rückruf-Abfrage ging nicht: {f}")
            break
        # Nur Rückrufe für das Fahrzeug selbst ("V"), nicht für Zubehör-Teile anderer Firmen ("E")
        liste = [{"nr": r.get("NHTSACampaignNumber"), "teil": r.get("Component"),
                  "datum": r.get("ReportReceivedDate"), "text": r.get("Summary"), "folge": r.get("Consequence"),
                  "abhilfe": r.get("Remedy")}
                 for r in antwort.get("results", []) if "V" in (r.get("NHTSACampaignNumber") or "")]
        try:
            db.execute("INSERT OR REPLACE INTO rueckrufe VALUES (?,?,?)",
                       (schl, json.dumps(liste), datetime.now().isoformat(timespec="seconds")))
        except sqlite3.IntegrityError:
            continue   # alte Tabelle mit Zahlen-Schlüssel nimmt "mustang:2012" nicht an
        db.commit()


def alle(db) -> tuple[dict, dict]:
    """Gibt ({vin: daten}, {jahr: [rückrufe]}) für die Übersicht zurück."""
    _tabellen(db)
    vins = {z[0]: json.loads(z[1]) for z in db.execute("SELECT vin, daten FROM vin_info")}
    rueck = {z[0]: json.loads(z[1]) for z in db.execute("SELECT jahr, daten FROM rueckrufe")}
    return vins, rueck


def pruefen(vin: str, info: dict | None, baujahr, profil: str = "c5") -> dict | None:
    """Vergleicht die Angaben aus der VIN mit dem Inserat. Ergebnis für die Karte."""
    if not info:
        return None
    if info.get("ErrorCode", "0").split(",")[0].strip() not in ("0", ""):
        return {"ok": False, "text": "VIN ungültig oder Tippfehler im Inserat"}
    teile = [info.get("ModelYear"), info.get("Make", "").title(), info.get("Model"), info.get("Trim"), info.get("BodyClass"),
             (info.get("DisplacementL") + " l") if info.get("DisplacementL") else "", info.get("EngineModel"),
             ("Werk " + info.get("PlantCity", "").title()) if info.get("PlantCity") else ""]
    text = " · ".join(t for t in teile if t)
    warnung = ""
    if profil in ("s197", "s550"):
        if "mustang" not in (info.get("Model") or "").lower():
            warnung = "VIN gehört zu keinem Mustang!"
        elif info.get("DisplacementL") and not 4.9 <= float(info["DisplacementL"] or 0) <= 5.9:
            warnung = f"VIN sagt {info['DisplacementL']} l Motor – kein 5,0-l-V8!"
        elif baujahr and info.get("ModelYear") and str(baujahr) != info["ModelYear"]:
            warnung = f"Inserat sagt {baujahr}, VIN sagt Modelljahr {info['ModelYear']}"
    elif profil.startswith("bmw"):
        modell = f"{info.get('Model') or ''} {info.get('Trim') or ''} {info.get('Series') or ''}".lower()
        if "bmw" not in (info.get("Make") or "").lower():
            warnung = "VIN gehört zu keinem BMW!"
        elif ("535" in modell and profil == "bmw5g") or ("540" in modell and profil == "bmw5f"):
            warnung = f"VIN sagt {info.get('Model')} – anderes Modell als im Inserat"
    elif profil[:2] in ("s4", "s5", "s6", "s7"):
        if "audi" not in (info.get("Make") or "").lower():
            warnung = "VIN gehört zu keinem Audi!"
        elif info.get("Model") and profil[:2] not in info["Model"].lower():
            warnung = f"VIN sagt {info['Model']} – kein {profil[:2].upper()}!"
    elif "corvette" not in (info.get("Model") or "").lower():
        warnung = "VIN gehört zu keiner Corvette!"
    elif profil == "c7z06" and info.get("Trim") and "Z06" not in info["Trim"].upper():
        warnung = f"VIN gehört zu einer {info['Trim']} – keine Z06!"
    elif baujahr and info.get("ModelYear") and str(baujahr) != info["ModelYear"]:
        warnung = f"Inserat sagt {baujahr}, VIN sagt Modelljahr {info['ModelYear']}"
    return {"ok": not warnung, "text": text, "warnung": warnung,
            "jahr": int(info["ModelYear"]) if (info.get("ModelYear") or "").isdigit() else None}
