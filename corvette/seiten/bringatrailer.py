"""Seiten-Modul für Bring a Trailer (USA, Online-Auktionen).

Die Seite /auctions/ enthält ALLE laufenden Auktionen im Datenblock
"var auctionsCurrentInitialData = {...}". Wir nehmen daraus die Corvettes.
Preis = aktuelles Höchstgebot (steigt bis zum Auktionsende).
"""
import json
import re
from datetime import datetime, timezone

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "Bring a Trailer"
KUERZEL = "bringatrailer"
ADRESSE = "https://bringatrailer.com/auctions/"


def suchen(melde=print):
    html = abrufen(ADRESSE, zeitlimit=180)
    m = re.search(r"var\s+auctionsCurrentInitialData\s*=\s*", html)
    if not m:
        raise SeitenFehler("Bring a Trailer: Datenblock nicht gefunden")
    auktionen = json.JSONDecoder().raw_decode(html, m.end())[0].get("items") or []
    if len(auktionen) < 100:  # normalerweise rund 1.000 laufende Auktionen
        raise SeitenFehler(f"Bring a Trailer: nur {len(auktionen)} Auktionen – Seite unvollständig?")
    funde = []
    for a in auktionen:
        titel = a.get("title") or ""
        if not re.search(profile.F("titel"), titel, re.I):
            continue
        jahr = re.search(r"\b(19\d\d|20\d\d)\b", titel)
        meilen = re.search(r"([\d,.]+)(k?)-Mile", titel)
        km_text = re.search(r"([\d,.]+)(k?)-Kilomet", titel)
        def _wert(t):
            return int(float(t.group(1).replace(",", "")) * (1000 if t.group(2) else 1)) if t else None
        bild = (a.get("thumbnail_url") or "").split("?")[0]
        fz = fahrzeug_bauen(
            quelle=KUERZEL, quell_id=a["id"], titel=titel,
            link=(a.get("url") or "").replace("/de/listing/", "/listing/"),
            land_code=a.get("country_code") or "US",
            preis=a.get("current_bid") or None, waehrung=a.get("currency") or "USD",
            meilen=_wert(meilen), km=_wert(km_text),
            modelljahr=int(jahr.group(1)) if jahr else None,
            beschreibung=a.get("excerpt") or "",
            fotos=[bild + "?w=1024"] if bild else [],
            lat=a.get("lat"), lon=a.get("lon"),
            auktion_ende=datetime.fromtimestamp(a["timestamp_end"], timezone.utc).isoformat()
            if a.get("timestamp_end") else "",
            art="Auktion (Höchstgebot" + (", ohne Mindestpreis)" if a.get("noreserve") else ")"),
        )
        if fz:
            funde.append(fz)
    melde(f"  {len(auktionen)} laufende Auktionen durchgesehen")
    return funde
