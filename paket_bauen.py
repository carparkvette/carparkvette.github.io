"""Baut das Weitergabe-Paket (ZIP) für Freunde und Kollegen – OHNE deine privaten Daten.

Nicht im Paket: mail_zugang.txt (Gmail-App-Passwort!), ebay_zugang.txt, Fotos (werden beim
Empfänger neu geladen), Protokolle, die automatische Aufgabe (wird beim Empfänger neu eingerichtet).
Die Datenbank mit allen gefundenen Autos ist dabei – so hat der Empfänger sofort alles.
"""
import re
import sqlite3
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
NICHT_MITNEHMEN = {"mail_zugang.txt", "ebay_zugang.txt", "automatisch.vbs", "corvette_angebote.html",
                   "paket_bauen.py", "weitergeben.bat"}
NICHT_ORDNER = {"__pycache__", ".claude", "fotos"}


def schreibtisch() -> Path:
    erg = subprocess.run(["powershell.exe", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                         capture_output=True, text=True)
    pfad = Path(erg.stdout.strip() or Path.home() / "Desktop")
    return pfad if pfad.is_dir() else ORDNER


def main():
    ziel = schreibtisch() / f"Corvette-C5-Sucher_{datetime.now():%Y-%m-%d}.zip"
    with tempfile.TemporaryDirectory() as tmp:
        # Kopie der Datenbank, aus der die Merk-/Foto-Angaben entfernt werden
        db_kopie = Path(tmp) / "corvette.db"
        quelle = sqlite3.connect(ORDNER / "daten" / "corvette.db")
        ziel_db = sqlite3.connect(db_kopie)
        quelle.backup(ziel_db)
        quelle.close()
        ziel_db.execute("UPDATE fahrzeuge SET foto_lokal=NULL")
        ziel_db.commit()
        ziel_db.execute("VACUUM")
        ziel_db.close()

        with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
            for datei in ORDNER.rglob("*"):
                rel = datei.relative_to(ORDNER)
                if datei.is_dir() or any(t in NICHT_ORDNER for t in rel.parts):
                    continue
                if rel.name in NICHT_MITNEHMEN or rel.suffix in (".log", ".sperre", ".pyc"):
                    continue
                if rel.parts[0] == "daten":
                    continue  # Datenbank kommt als bereinigte Kopie
                inhalt = datei.read_bytes()
                if rel.as_posix() == "corvette/einstellungen.py":
                    # Wohnort wird beim Empfänger neu gefragt
                    text = inhalt.decode("utf-8")
                    text = re.sub(r'HEIMAT_NAME = ".*"', 'HEIMAT_NAME = "(wird beim Einrichten gefragt)"', text)
                    inhalt = text.encode("utf-8")
                z.writestr(f"Corvette-C5-Sucher/{rel.as_posix()}", inhalt)
            z.write(db_kopie, "Corvette-C5-Sucher/daten/corvette.db")
            z.writestr("Corvette-C5-Sucher/LIESMICH.txt",
                       "CORVETTE-C5-SUCHER\r\n\r\n"
                       "So geht's (2 Schritte):\r\n"
                       "1. Diesen Ordner an einen festen Platz kopieren, z. B. nach C:\\Corvette-C5-Sucher\r\n"
                       "   (nicht im Download-Ordner oder in der ZIP-Datei lassen).\r\n"
                       "2. Doppelklick auf  einrichten.bat  und die Fragen beantworten (Postleitzahl).\r\n\r\n"
                       "Fertig! Der PC sucht dann automatisch alle 30 Minuten nach neuen Corvette C5.\r\n"
                       "Die Übersicht: corvette_angebote.html (Doppelklick).\r\n"
                       "Alles Weitere steht in ANLEITUNG.md (Rechtsklick -> Öffnen mit -> Editor).\r\n")
    groesse = round(ziel.stat().st_size / 1024 / 1024, 1)
    print(f"Paket fertig: {ziel} ({groesse} MB)")
    print("Das kannst du jetzt per E-Mail, WhatsApp, USB-Stick oder OneDrive verschicken.")


if __name__ == "__main__":
    main()
