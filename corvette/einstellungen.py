"""Zentrale Einstellungen. Hier kannst du gefahrlos Werte ändern."""
import json
import os
import sys
from pathlib import Path

# Läuft das Programm in der Cloud (GitHub)? Dann gibt es keinen Bildschirm, keine Windows-Meldungen
# und keinen Platz für hunderte MB Fotos.
CLOUD = os.environ.get("CORVETTE_CLOUD") == "1"

# Ordner des Projekts (C:\Corvette)
PROJEKT_ORDNER = Path(__file__).resolve().parent.parent
DATEN_ORDNER = PROJEKT_ORDNER / "daten"
FOTO_ORDNER = DATEN_ORDNER / "fotos"
DATENBANK_DATEI = DATEN_ORDNER / "corvette.db"
BERICHT_DATEI = PROJEKT_ORDNER / "corvette_angebote.html"

# Die C5 wurde in den US-Modelljahren 1997 bis 2004 gebaut.
# Wir suchen nach MODELLJAHR, nicht nach Erstzulassung.
C5_MODELLJAHRE = range(1997, 2005)  # 1997, 1998, ..., 2004

# Welche Autos gesucht werden (siehe profile.py). Weglassen, was man nicht braucht.
#   "c5"    = Corvette C5 (1997–2004), jeder Zustand
#   "c6"    = Corvette C6 (2005–2013), alle Varianten, jeder Zustand
#   "c7z06" = Corvette C7 Z06 (2015–2019), ohne Totalschäden
AKTIVE_PROFILE = ["c5", "c6", "c7z06", "s197", "s550", "bmw5f", "bmw5g", "bmw5d", "s6c7", "s7c7", "s4b5", "s4b8", "s4b9", "s5_8t", "s5b9"]

# Höflich zu den Webseiten sein: Sekunden Pause zwischen zwei Abrufen.
PAUSE_ZWISCHEN_ABRUFEN = 2.0
# Wie lange auf eine Antwort gewartet wird (Sekunden), und wie oft neu versucht wird.
ZEITLIMIT = 120
VERSUCHE = 3

# Hauptfoto jedes Autos lokal speichern, damit es auch nach dem Verschwinden
# des Inserats noch sichtbar ist.
FOTOS_HERUNTERLADEN = not CLOUD

# Dein Standort: Von hier aus wird die Entfernung (Luftlinie) berechnet.
# Er steht NICHT hier, sondern privat in daten/heimat.json (legt einrichten.py an) – so landet er
# nie in der öffentlichen Webseite. Auf der Webseite trägt jeder seinen eigenen Ort ein.
def _heimat():
    try:
        h = json.loads((DATEN_ORDNER / "heimat.json").read_text(encoding="utf-8"))
        return h["name"], float(h["lat"]), float(h["lon"])
    except Exception:  # noqa: BLE001
        return "", None, None


HEIMAT_NAME, HEIMAT_LAT, HEIMAT_LON = _heimat()

# ---- Import-Rechner: Was kostet ein Auto von außerhalb der EU fertig in Deutschland? ----
# Alle Werte sind Schätzungen – vor dem Kauf ein konkretes Angebot einholen!
IMPORT_TRANSPORT_USA = 2000       # € Transport zum Hafen + Container nach Bremerhaven + Abholung
IMPORT_TRANSPORT_JAPAN = 3000      # € Container Japan -> Bremerhaven inkl. Hafen/Spedition (auch Australien/Neuseeland)
IMPORT_TRANSPORT_EUROPA = 800     # € Überführung aus der Schweiz, Norwegen, GB, Serbien …
IMPORT_ZOLL = 0.10                # 10 % Zoll auf Pkw (prüfen, ob noch aktuell – EU/USA verhandeln)
IMPORT_EUST = 0.19                # 19 % Einfuhrumsatzsteuer
IMPORT_UMBAU_USA = 2500           # € Umrüstung (Blinker, Licht) + Vollgutachten + TÜV + Zulassung
IMPORT_UMBAU_EUROPA = 600         # € TÜV-Einzelabnahme + Zulassung
AUKTION_GEBUEHR_USA = 900         # € Käufer- und Maklergebühren bei Copart/IAAI (ca.)
# ---- Import in die SCHWEIZ (wird gezeigt, wenn jemand auf der Webseite einen Schweizer Wohnort einträgt) ----
CH_TRANSPORT_USA = 2300
CH_TRANSPORT_JAPAN = 3300         # € Japan -> Europa -> Schweiz           # € Container nach Antwerpen/Bremerhaven + Lkw in die Schweiz
CH_TRANSPORT_EUROPA = 700         # € Überführung aus Deutschland/EU in die Schweiz
CH_ZOLL_EUR = 190                 # Zoll nach Gewicht: ca. CHF 12 je 100 kg → Corvette (~1.500 kg) ≈ 190 €
CH_AUTOMOBILSTEUER = 0.04         # 4 % Automobilsteuer
CH_MWST = 0.081                   # 8,1 % Mehrwertsteuer
CH_PRUEFUNG_USA = 3500            # € Abgas-/Lärmgutachten, Umbau (Licht), MFK, Zulassung für US-Autos
CH_PRUEFUNG_EUROPA = 900          # € MFK-Prüfung + Zulassung für EU-Autos
# Ab 30 Jahren (Originalzustand, Sammlerstück): 0 % Zoll und nur 7 % Einfuhrumsatzsteuer
OLDTIMER_AB_JAHREN = 30

# ---- Schnäppchen-Erkennung ----
SCHNAEPPCHEN_AB_PROZENT = 15      # so viel unter dem Marktpreis = "Schnäppchen"

# ---- Übersicht zusätzlich in diesen Ordner kopieren (z. B. OneDrive → aufs Handy) ----
# None = automatisch OneDrive suchen; "" = ausschalten
HANDY_ORDNER = "" if CLOUD else None

# ---- Benachrichtigung bei neuen C5 (Windows-Meldung + E-Mail) ----
# Welche Autos sollen gemeldet werden? None = egal.
MELDEN_MAX_PREIS_EUR = None          # z. B. 30000 → nur Autos bis 30.000 €
MELDEN_MAX_ENTFERNUNG_KM = None      # z. B. 1500 → nur Autos bis 1.500 km Luftlinie (Europa)
MELDEN_LAENDER = None                # z. B. ["Deutschland", "Polen", "Tschechien"]
MELDEN_PREISSENKUNGEN = True         # auch melden, wenn ein bekanntes Auto billiger wird
MELDEN_WINDOWS = sys.platform == "win32"               # Meldung unten rechts auf dem Bildschirm
# Zugangsdaten für die E-Mail stehen in C:\Corvette\mail_zugang.txt (siehe ANLEITUNG.md)
MAIL_ZUGANG_DATEI = PROJEKT_ORDNER / "mail_zugang.txt"

# Ersatz-Wechselkurse (1 Einheit = x Euro), falls die aktuellen Kurse der
# Europäischen Zentralbank gerade nicht abrufbar sind.
EURO_KURS = {"EUR": 1.0, "USD": 0.86, "CAD": 0.62, "CHF": 1.07, "GBP": 1.15,
             "PLN": 0.235, "CZK": 0.041, "HUF": 0.0026, "RON": 0.197, "BGN": 0.511, "BAM": 0.5113, "RSD": 0.00853,
             "SEK": 0.091, "NOK": 0.085, "DKK": 0.134, "JPY": 0.0057, "AUD": 0.56, "NZD": 0.51,
             "MXN": 0.047, "ZAR": 0.049, "UAH": 0.021,
             "MYR": 0.20, "THB": 0.026, "AED": 0.235, "BRL": 0.16, "INR": 0.0102, "KRW": 0.00063,
             "ARS": 0.0007, "CLP": 0.0009, "UYU": 0.021, "COP": 0.00021, "PEN": 0.25}
