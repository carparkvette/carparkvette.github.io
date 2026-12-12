"""Speichert alle Funde dauerhaft in einer SQLite-Datenbank (eine einzelne Datei).

- Neue Autos werden mit Fund-Datum angelegt.
- Bekannte Autos werden aktualisiert (Preisänderungen kommen in den Preisverlauf).
- Autos, die bei einer VOLLSTÄNDIGEN Suche nicht mehr auftauchen, bleiben
  gespeichert und werden als "nicht mehr online" markiert.
"""
import json
import sqlite3
from dataclasses import asdict
from datetime import datetime, timedelta

from .einstellungen import DATEN_ORDNER, DATENBANK_DATEI
from .fahrzeug import Fahrzeug

FELDER = ["quelle", "quell_id", "titel", "link", "baujahr", "preis", "waehrung", "preis_eur",
          "km", "land", "standort", "verkaeufer", "zustand", "zustand_details", "vin",
          "variante", "farbe", "getriebe", "beschreibung", "fotos", "haendler_link",
          "erstzulassung", "c5_sicherheit", "c5_grund", "plz", "lat", "lon", "ps", "art", "auktion_ende", "profil", "online_seit"]

# Spalten, die in späteren Programmversionen dazugekommen sind
NEUE_SPALTEN = {"erstzulassung": "TEXT", "c5_sicherheit": "TEXT", "c5_grund": "TEXT",
                "plz": "TEXT", "lat": "REAL", "lon": "REAL", "ps": "INTEGER", "art": "TEXT", "auktion_ende": "TEXT", "profil": "TEXT", "online_seit": "TEXT"}


def jetzt() -> str:
    return datetime.now().isoformat(timespec="seconds")


def oeffnen() -> sqlite3.Connection:
    DATEN_ORDNER.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATENBANK_DATEI)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS fahrzeuge (
            schluessel TEXT PRIMARY KEY,
            quelle TEXT, quell_id TEXT, titel TEXT, link TEXT,
            baujahr INTEGER, preis REAL, waehrung TEXT, preis_eur REAL, km INTEGER,
            land TEXT, standort TEXT, verkaeufer TEXT,
            zustand TEXT, zustand_details TEXT, vin TEXT, variante TEXT,
            farbe TEXT, getriebe TEXT, beschreibung TEXT,
            fotos TEXT,              -- Liste der Foto-Adressen (JSON)
            haendler_link TEXT,
            foto_lokal TEXT,         -- gespeichertes Hauptfoto (Dateiname)
            gefunden_am TEXT,        -- erster Fund
            zuletzt_gesehen TEXT,
            online INTEGER DEFAULT 1,
            offline_seit TEXT
        );
        CREATE TABLE IF NOT EXISTS preisverlauf (
            schluessel TEXT, datum TEXT, preis REAL, waehrung TEXT
        );
        CREATE TABLE IF NOT EXISTS suchlaeufe (
            quelle TEXT, start TEXT, ende TEXT, gefunden INTEGER,
            vollstaendig INTEGER, fehler TEXT
        );
        CREATE TABLE IF NOT EXISTS pausen (   -- Inserat war offline und kam wieder
            schluessel TEXT, weg TEXT, wieder TEXT
        );
        CREATE TABLE IF NOT EXISTS orte (   -- gemerkte Koordinaten von Orten
            ort TEXT PRIMARY KEY, lat REAL, lon REAL
        );
    """)
    vorhanden = {z["name"] for z in db.execute("PRAGMA table_info(fahrzeuge)")}
    for spalte, typ in NEUE_SPALTEN.items():
        if spalte not in vorhanden:
            db.execute(f"ALTER TABLE fahrzeuge ADD COLUMN {spalte} {typ}")
    db.execute("UPDATE fahrzeuge SET profil='c5' WHERE profil IS NULL OR profil=''")
    # eBay: keine Benutzernamen von Verkäufern behalten (eBay-Regel "Marketplace Account Deletion")
    db.execute("UPDATE fahrzeuge SET verkaeufer='' WHERE quelle='ebay' AND verkaeufer NOT IN ('', 'Händler', 'Privat')")
    # MarketCheck liefert nur neue Inserate: nach 45 Tagen ohne neue Meldung gilt ein Auto als weg
    db.execute("UPDATE fahrzeuge SET online=0, offline_seit=? WHERE quelle='marketcheck' AND online=1 AND zuletzt_gesehen < ?",
               (jetzt(), (datetime.now() - timedelta(days=45)).isoformat(timespec="seconds")))
    db.commit()
    return db


def ort_holen(db, ort: str):
    z = db.execute("SELECT lat, lon FROM orte WHERE ort=?", (ort,)).fetchone()
    return (z["lat"], z["lon"]) if z else None


def ort_merken(db, ort: str, lat, lon):
    db.execute("INSERT OR REPLACE INTO orte VALUES (?,?,?)", (ort, lat, lon))
    db.commit()


def ohne_koordinaten(db):
    return db.execute("SELECT schluessel, land, plz, standort FROM fahrzeuge "
                      "WHERE lat IS NULL AND online=1").fetchall()


def koordinaten_setzen(db, schluessel, lat, lon):
    db.execute("UPDATE fahrzeuge SET lat=?, lon=? WHERE schluessel=?", (lat, lon, schluessel))


def speichern(db: sqlite3.Connection, quelle: str, fahrzeuge: list[Fahrzeug],
              vollstaendig: bool, profile_ids=None) -> dict:
    """Trägt die Funde einer Webseite ein. Gibt eine kleine Statistik zurück."""
    zeit = jetzt()
    statistik = {"neu": 0, "bekannt": 0, "preis_geaendert": 0, "verschwunden": 0, "wieder_da": 0,
                 "neue_liste": [], "billiger_liste": [], "weg_liste": []}   # für die Benachrichtigung
    gesehen = set()

    for fz in fahrzeuge:
        werte = asdict(fz)
        werte["fotos"] = json.dumps(fz.fotos)
        gesehen.add(fz.schluessel)
        alt = db.execute("SELECT preis, preis_eur, online, offline_seit FROM fahrzeuge WHERE schluessel=?",
                         (fz.schluessel,)).fetchone()
        if alt is None:
            statistik["neu"] += 1
            statistik["neue_liste"].append(fz.schluessel)
            db.execute(
                f"INSERT INTO fahrzeuge (schluessel, {', '.join(FELDER)}, gefunden_am, zuletzt_gesehen, online) "
                f"VALUES (?, {', '.join('?' * len(FELDER))}, ?, ?, 1)",
                [fz.schluessel] + [werte[f] for f in FELDER] + [zeit, zeit])
            db.execute("INSERT INTO preisverlauf VALUES (?,?,?,?)",
                       (fz.schluessel, zeit, fz.preis, fz.waehrung))
        else:
            statistik["bekannt"] += 1
            if not alt["online"]:
                statistik["wieder_da"] += 1
                db.execute("INSERT INTO pausen VALUES (?,?,?)", (fz.schluessel, alt["offline_seit"] or "", zeit))
            if alt["preis"] != fz.preis:
                statistik["preis_geaendert"] += 1
                if alt["preis_eur"] and fz.preis_eur and fz.preis_eur < alt["preis_eur"]:
                    statistik["billiger_liste"].append((fz.schluessel, alt["preis_eur"]))
                db.execute("INSERT INTO preisverlauf VALUES (?,?,?,?)",
                           (fz.schluessel, zeit, fz.preis, fz.waehrung))
            db.execute(
                f"UPDATE fahrzeuge SET {', '.join(f + '=?' for f in FELDER)}, "
                f"zuletzt_gesehen=?, online=1, offline_seit=NULL WHERE schluessel=?",
                [werte[f] for f in FELDER] + [zeit, fz.schluessel])

    if vollstaendig:
        # Alles von dieser Quelle, was jetzt fehlt, ist nicht mehr online.
        # Nur Autos der gerade durchsuchten Fahrzeugfamilie (sonst würde die Mustang-Suche alle Corvettes "verlieren")
        if profile_ids:
            noch_online = db.execute(
                f"SELECT schluessel FROM fahrzeuge WHERE quelle=? AND online=1 AND COALESCE(profil,'c5') IN ({','.join('?' * len(profile_ids))})",
                (quelle, *profile_ids)).fetchall()
        else:
            noch_online = db.execute("SELECT schluessel FROM fahrzeuge WHERE quelle=? AND online=1",
                                     (quelle,)).fetchall()
        for zeile in noch_online:
            if zeile["schluessel"] not in gesehen:
                statistik["verschwunden"] += 1
                statistik["weg_liste"].append(zeile["schluessel"])
                db.execute("UPDATE fahrzeuge SET online=0, offline_seit=? WHERE schluessel=?",
                           (zeit, zeile["schluessel"]))
    db.commit()
    return statistik


def suchlauf_merken(db, quelle, start, gefunden, vollstaendig, fehler=""):
    db.execute("INSERT INTO suchlaeufe VALUES (?,?,?,?,?,?)",
               (quelle, start, jetzt(), gefunden, int(vollstaendig), fehler))
    db.commit()


def ohne_lokales_foto(db, auch_fehlgeschlagene: bool = False):
    """Autos ohne gespeichertes Foto. auch_fehlgeschlagene: frühere Fehlversuche ("-") nochmal probieren."""
    bedingung = "foto_lokal IS NULL OR foto_lokal='' OR foto_lokal='-'" if auch_fehlgeschlagene else \
        "foto_lokal IS NULL OR foto_lokal=''"
    return db.execute(f"SELECT schluessel, fotos FROM fahrzeuge WHERE ({bedingung}) AND fotos != '[]' "
                      f"AND online=1").fetchall()


def foto_merken(db, schluessel, dateiname):
    db.execute("UPDATE fahrzeuge SET foto_lokal=? WHERE schluessel=?", (dateiname, schluessel))


def pausen(db) -> dict:
    """Schlüssel -> Liste von [offline seit, wieder da] (dasselbe Inserat war zwischendurch weg)."""
    erg = {}
    for z in db.execute("SELECT * FROM pausen ORDER BY wieder"):
        erg.setdefault(z["schluessel"], []).append([z["weg"], z["wieder"]])
    return erg


def alle(db):
    zeilen = db.execute("SELECT * FROM fahrzeuge").fetchall()
    verlauf = {}
    for v in db.execute("SELECT * FROM preisverlauf ORDER BY datum"):
        verlauf.setdefault(v["schluessel"], []).append({"datum": v["datum"][:10], "preis": v["preis"]})
    return zeilen, verlauf
