"""Beschreibt ein gefundenes Fahrzeug-Inserat – egal von welcher Webseite.

Jedes Seiten-Modul liefert seine Funde in genau dieser Form ab. Dadurch
können Datenbank und HTML-Seite mit allen Webseiten gleich umgehen.
"""
from dataclasses import dataclass, field

# Ländercode (ISO) -> deutscher Name. Alle Module benutzen diese Namen.
LAENDER = {
    "US": "USA", "CA": "Kanada", "DE": "Deutschland", "AT": "Österreich", "CH": "Schweiz",
    "NL": "Niederlande", "BE": "Belgien", "LU": "Luxemburg", "FR": "Frankreich", "IT": "Italien",
    "ES": "Spanien", "PL": "Polen", "CZ": "Tschechien", "SK": "Slowakei", "HU": "Ungarn",
    "RO": "Rumänien", "BG": "Bulgarien", "SE": "Schweden", "NO": "Norwegen", "DK": "Dänemark",
    "FI": "Finnland", "GB": "Großbritannien", "LI": "Liechtenstein", "PT": "Portugal",
    "HR": "Kroatien", "SI": "Slowenien", "RS": "Serbien", "LV": "Lettland", "LT": "Litauen",
    "EE": "Estland", "BA": "Bosnien", "GR": "Griechenland", "IE": "Irland", "UA": "Ukraine", "JP": "Japan", "MX": "Mexiko", "AR": "Argentinien", "CL": "Chile", "UY": "Uruguay", "ZA": "Südafrika", "AU": "Australien", "NZ": "Neuseeland", "MY": "Malaysia", "TH": "Thailand", "AE": "Emirate", "BR": "Brasilien",
}


@dataclass
class Fahrzeug:
    quelle: str                 # Kurzname der Webseite, z. B. "uscartrader"
    quell_id: str               # eindeutige Nummer des Inserats auf dieser Seite
    titel: str                  # Überschrift des Inserats
    link: str                   # Link zum Inserat
    baujahr: int | None = None  # US-Modelljahr
    preis: float | None = None  # Preis in Originalwährung (None = auf Anfrage)
    waehrung: str = "USD"
    preis_eur: float | None = None
    km: int | None = None       # Kilometerstand
    land: str = ""              # z. B. "USA", "Kanada", "Deutschland" (siehe LAENDER unten)
    standort: str = ""          # z. B. "Houston, TX"
    verkaeufer: str = ""
    zustand: str = "Gebraucht"  # siehe zustand.py
    zustand_details: str = ""   # Begründung, z. B. gefundene Stichwörter
    vin: str = ""               # Fahrgestellnummer
    variante: str = ""          # z. B. "Z06", "Cabrio", "Coupé"
    farbe: str = ""
    getriebe: str = ""
    beschreibung: str = ""
    fotos: list[str] = field(default_factory=list)
    haendler_link: str = ""     # Originalinserat beim Händler, falls vorhanden
    erstzulassung: str = ""     # z. B. "05/2004" (bei europäischen Seiten)
    c5_sicherheit: str = "sicher"  # "sicher" oder "vermutlich"
    c5_grund: str = ""          # warum das Programm es für eine C5 hält
    plz: str = ""
    lat: float | None = None    # Koordinaten des Standorts (für die Entfernung)
    lon: float | None = None
    ps: int | None = None
    art: str = "Festpreis"      # "Festpreis", "Auktion", "Verhandlungsbasis"
    auktion_ende: str = ""
    profil: str = "c5"          # welches gesuchte Auto (siehe profile.py)
    online_seit: str = ""       # seit wann das Inserat laut Webseite online ist (ISO-Zeit, wenn bekannt)      # Ende/Termin der Auktion als ISO-Zeit in UTC, z. B. "2026-12-14T16:30:00+00:00"

    @property
    def schluessel(self) -> str:
        """Eindeutiger Schlüssel über alle Webseiten hinweg."""
        return f"{self.quelle}:{self.quell_id}"
