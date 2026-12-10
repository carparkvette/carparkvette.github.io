"""Prüft, ob das erste Foto eines Inserats wirklich lädt – und merkt sich einen Fingerabdruck davon.

Manche Händler-Bildserver (vor allem bei USCar Trader) antworten nicht – dann zeigt die Seite
ein Auto ohne Bilder. Solche Autos werden versteckt. Ihre Fotos werden bei JEDEM Lauf erneut
geprüft; sobald der Bildserver wieder antwortet, ist das Auto automatisch wieder sichtbar.
Funktionierende Fotos werden nur alle paar Tage nachgeprüft (spart Zeit und Datenvolumen):
Es werden nur die ersten Bytes geladen, nicht das ganze Bild.

Der Fingerabdruck (aus den ersten 4 KB) dient dem Echtheits-Check: Dieselbe Bilddatei in zwei
Inseraten verschiedener Verkäufer ergibt denselben Fingerabdruck.
"""
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

KENNUNG = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
OK_NEU_PRUEFEN_TAGE = 3
MAX_PRO_LAUF = 3000
BILD_ANFANG = (b"\xff\xd8\xff", b"\x89PN", b"RIF", b"GIF")


def _tabelle(db):
    db.execute("CREATE TABLE IF NOT EXISTS foto_check (schluessel TEXT PRIMARY KEY, url TEXT, ok INTEGER, geprueft TEXT)")
    spalten = [z[1] for z in db.execute("PRAGMA table_info(foto_check)")]
    if "hash" not in spalten:
        db.execute("ALTER TABLE foto_check ADD COLUMN hash TEXT")


def fingerabdruecke(db) -> dict:
    """{schluessel: Fingerabdruck des ersten Fotos}"""
    try:
        return {z[0]: z[1] for z in db.execute("SELECT schluessel, hash FROM foto_check WHERE ok=1 AND hash IS NOT NULL")}
    except Exception:
        return {}


def _laedt(url: str):
    """(lädt?, Fingerabdruck)"""
    try:
        anfrage = urllib.request.Request(url, headers={"User-Agent": KENNUNG, "Range": "bytes=0-4095",
                                                      "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"})
        with urllib.request.urlopen(anfrage, timeout=12) as antwort:
            art = (antwort.headers.get("Content-Type") or "").lower()
            anfang = antwort.read(4096)
            if antwort.status not in (200, 206) or len(anfang) < 600:
                return False, None
            # manche Server schicken eine HTML-Fehlerseite statt eines Bildes
            ok = art.startswith("image/") or anfang[:3] in BILD_ANFANG
            return ok, hashlib.sha1(anfang).hexdigest()[:16] if ok else None
    except Exception:
        return False, None


def pruefen(db, zeilen, melde=print) -> dict:
    """Gibt {schluessel: True/False} für alle Online-Autos mit Fotos zurück."""
    _tabelle(db)
    bekannt = {z["schluessel"]: z for z in db.execute("SELECT * FROM foto_check")}
    grenze = (datetime.now() - timedelta(days=OK_NEU_PRUEFEN_TAGE)).isoformat(timespec="seconds")
    ergebnis, zu_pruefen = {}, []
    for z in zeilen:
        if not z["online"]:
            continue
        fotos = json.loads(z["fotos"] or "[]")
        if not fotos:
            continue
        url, alt = fotos[0], bekannt.get(z["schluessel"])
        if alt and alt["url"] == url and alt["ok"] and alt["hash"] and (alt["geprueft"] or "") > grenze:
            ergebnis[z["schluessel"]] = True
            continue
        # Reihenfolge: zuerst nie geprüfte, dann kaputte (vielleicht wieder da), dann alte
        rang = 0 if not alt or alt["url"] != url else 1 if not alt["ok"] else 2
        zu_pruefen.append((rang, z["schluessel"], url))
        if alt and alt["url"] == url:
            ergebnis[z["schluessel"]] = bool(alt["ok"])      # bis zur neuen Prüfung der alte Stand
    zu_pruefen.sort()
    zu_pruefen = zu_pruefen[:MAX_PRO_LAUF]
    if zu_pruefen:
        with ThreadPoolExecutor(max_workers=16) as pool:
            antworten = list(pool.map(lambda x: _laedt(x[2]), zu_pruefen))
        jetzt = datetime.now().isoformat(timespec="seconds")
        for (_, schl, url), (ok, fp) in zip(zu_pruefen, antworten):
            ergebnis[schl] = ok
            db.execute("INSERT OR REPLACE INTO foto_check (schluessel, url, ok, geprueft, hash) VALUES (?,?,?,?,?)",
                       (schl, url, int(ok), jetzt, fp))
        db.commit()
        wieder = sum(1 for (r, s, _), (ok, _f) in zip(zu_pruefen, antworten) if r == 1 and ok)
        melde(f"  Fotos geprüft: {len(zu_pruefen)} · laden nicht: {sum(1 for x in antworten if not x[0])}"
              + (f" · wieder erreichbar: {wieder}" if wieder else ""))
    return ergebnis
