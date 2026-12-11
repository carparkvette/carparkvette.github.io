"""Gemeinsames Werkzeug für alle Seiten-Module: Webseiten höflich abrufen."""
import json
import re
import socket
import threading
import time
import urllib.parse
import urllib.error
import urllib.request

from ..einstellungen import PAUSE_ZWISCHEN_ABRUFEN, VERSUCHE, ZEITLIMIT

BROWSER_KENNUNG = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

PROGRAMM_KENNUNG = "Corvette-C5-Sucher/1.0 (privates Hobbyprojekt)"

# Pause und Reihenfolge gelten je Webseite (Host): mehrere Seiten dürfen gleichzeitig laufen,
# dieselbe Seite wird aber nie parallel und immer nur mit Pause gefragt.
_letzter_abruf: dict = {}
_host_sperren: dict = {}
_sperre_sperren = threading.Lock()


def _host_sperre(host):
    with _sperre_sperren:
        return _host_sperren.setdefault(host, threading.Lock())

# IPv4 zuerst: Manche Internetanschlüsse kommen über die neuere IPv6-Adresse nicht durch.
# Dann wartet jede Anfrage erst 30 Sekunden, bevor sie es über IPv4 versucht.
_original_getaddrinfo = socket.getaddrinfo


def _ipv4_zuerst(*args, **kwargs):
    return sorted(_original_getaddrinfo(*args, **kwargs), key=lambda a: a[0] != socket.AF_INET)


socket.getaddrinfo = _ipv4_zuerst


class SeitenFehler(Exception):
    """Eine Webseite konnte nicht (vollständig) gelesen werden."""


class Teilergebnis(Exception):
    """Ein Teil wurde gelesen, dann brach die Seite ab. Die gefundenen Autos werden
    gespeichert, aber nichts wird als 'nicht mehr online' markiert."""

    def __init__(self, grund: str, funde: list):
        super().__init__(grund)
        self.funde = funde


class Uebersprungen(Exception):
    """Die Seite ist absichtlich abgeschaltet (z. B. fehlt ein Zugangsschlüssel)."""


BOT_PRUEFUNG = re.compile(r"captcha|rbzns|winsocks\(\)|cf-challenge|challenge-platform|verifying (?:you|your connection)|"
                          r"are you a robot|bot manager|access denied|page unavailable", re.I)


def bot_pruefung(html: str) -> bool:
    """True, wenn die Antwort eine Bot-Prüfung statt der Seite ist (dann für heute aufhören – nichts umgehen)."""
    return len(html) < 20000 and bool(BOT_PRUEFUNG.search(html))


def abrufen(url: str, als_text: bool = True, pause: float = PAUSE_ZWISCHEN_ABRUFEN,
            versuche: int = VERSUCHE, zeitlimit: int = ZEITLIMIT, kennung: str = BROWSER_KENNUNG,
            kopfzeilen: dict | None = None, daten: bytes | None = None):
    """Lädt eine Adresse. Wartet zwischen Abrufen und versucht es bei Fehlern erneut.

    kopfzeilen – zusätzliche Angaben für den Server (z. B. Accept: application/json)
    daten      – wenn gesetzt, werden diese Daten gesendet (POST statt GET)
    """
    host = (urllib.parse.urlsplit(url).hostname or "").removeprefix("www.")
    senden = daten
    letzter_fehler = None
    for versuch in range(1, versuche + 1):
        with _host_sperre(host):
            warten = pause - (time.time() - _letzter_abruf.get(host, 0.0))
            if warten > 0:
                time.sleep(warten)
            try:
                koepfe = {"User-Agent": kennung, "Accept-Language": "de-DE,de;q=0.9,en;q=0.8"}
                koepfe.update(kopfzeilen or {})
                anfrage = urllib.request.Request(url, headers=koepfe, data=senden)
                with urllib.request.urlopen(anfrage, timeout=zeitlimit) as antwort:
                    inhalt = antwort.read()
                _letzter_abruf[host] = time.time()
                return inhalt.decode("utf-8", errors="replace") if als_text else inhalt
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as fehler:
                _letzter_abruf[host] = time.time()
                letzter_fehler = fehler
                if isinstance(fehler, urllib.error.HTTPError) and fehler.code in (403, 404, 410):
                    break
        if versuch < versuche:
            time.sleep(5 * versuch)
    raise SeitenFehler(f"Konnte {url} nicht laden: {letzter_fehler}")


def json_aus_skript(html: str, skript_id: str = "__NEXT_DATA__"):
    """Liest die versteckten Daten aus <script id="...">{...}</script>."""
    m = re.search(rf'<script[^>]*id="{re.escape(skript_id)}"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise SeitenFehler(f"Daten '{skript_id}' nicht gefunden – wurde die Seite umgebaut?")
    return json.loads(m.group(1))


def flight_text(html: str) -> str:
    """Neuere Next.js-Seiten verstecken ihre Daten in vielen self.__next_f.push(...)-Stücken.
    Diese Funktion setzt die Stücke wieder zu einem Text zusammen."""
    teile = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', html, re.S)
    return "".join(json.loads('"' + t + '"') for t in teile)


def objekte_mit(text: str, erster_schluessel: str) -> list:
    """Findet alle JSON-Objekte im Text, die mit {"erster_schluessel": ... beginnen."""
    dec, liste = json.JSONDecoder(), []
    for m in re.finditer(r'\{"' + re.escape(erster_schluessel) + '"', text):
        try:
            liste.append(dec.raw_decode(text, m.start())[0])
        except ValueError:
            pass
    return liste


def zahl_aus_text(text) -> int | None:
    """'160.000 km' -> 160000, '€ 8.500,-' -> 8500"""
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return int(text)
    ziffern = re.sub(r"[^\d]", "", str(text).split(",")[0])
    return int(ziffern) if ziffern else None


def jahr_aus_text(text) -> int | None:
    m = re.search(r"\b(19[5-9]\d|20[0-3]\d)\b", str(text or ""))
    return int(m.group(1)) if m else None


def hubraum_aus_text(text) -> float | None:
    """'5.7 V8' -> 5.7, '5,7L' -> 5.7, '5665 cm³' -> 5.7"""
    t = str(text or "")
    m = re.search(r"(?<![\d.,])([4-8])[.,](\d)\s*(?:l\b|liter|i\b|v8|\s)", t, re.I)
    if m:
        return float(f"{m.group(1)}.{m.group(2)}")
    m = re.search(r"\b(5[5-9]\d\d|6[0-9]\d\d|7[0-9]\d\d)\s*(?:cm|ccm|cc)", t, re.I)
    return round(int(m.group(1)) / 1000, 1) if m else None


def ps_aus_text(text) -> int | None:
    t = str(text or "")
    m = re.search(r"(?<![\d.,])(\d{2,3})\s*(?:PS|hp|HP|ch|CV|pk|KM|LE|hk)\b", t)
    if m:
        return int(m.group(1))
    m = re.search(r"(?<![\d.,])(\d{2,3})\s*kW", t)
    return round(int(m.group(1)) * 1.36) if m else None
