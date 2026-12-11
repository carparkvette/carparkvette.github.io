"""Seiten-Modul für Bonhams (Auktionshaus, weltweit – vor allem Sammlerautos).

/search/?q=<Suchwort> liefert die Lose im Next.js-Datenblock (lotData.pagesOfLots).
Nur Autos (Abteilung MOT-CAR), deren Auktion noch nicht beendet ist. Preis = unterer Schätzwert.
"""
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, json_aus_skript

NAME = "Bonhams (Auktionen)"
KUERZEL = "bonhams"
BASIS = "https://www.bonhams.com"


def suchen(melde=print):
    woerter = ["BMW 535i", "BMW 540i"] if profile.FAMILIE == "bmw5" else [f"{profile.F('Marke')} {profile.F('Modell')}"]
    funde, gelesen = {}, 0
    for wort in woerter:
        d = (json_aus_skript(abrufen(f"{BASIS}/search/?q={urllib.parse.quote(wort)}"))["props"]["pageProps"].get("lotData") or {})
        lose = [l for seite in d.get("pagesOfLots") or [] for l in seite]
        gelesen += len(lose)
        for l in lose:
            fz = _umwandeln(l)
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {gelesen} Lose gelesen")
    return list(funde.values())


def _umwandeln(l: dict):
    if (l.get("department") or {}).get("code") != "MOT-CAR" or (l.get("flags") or {}).get("isAuctionEnded"):
        return None
    preis = l.get("price") or {}
    land = (l.get("country") or {}).get("code") or ""
    nr = (l.get("lotNo") or {}).get("full") or l.get("lotId") or ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=l.get("lotUniqueId") or l.get("id"), titel=l.get("title") or "",
        link=f"{BASIS}/auction/{l.get('auctionId')}/lot/{nr}/{l.get('slug') or ''}/", land_code=land or "GB",
        preis=preis.get("estimateLow") or None, waehrung=(l.get("currency") or {}).get("iso_code") or "GBP",
        modell=l.get("title") or "", art="Auktion", auktion_ende=(l.get("hammerTime") or {}).get("datetime") or "",
        fotos=[(l.get("image") or {}).get("url")] if (l.get("image") or {}).get("url") else [],
        verkaeufer="Bonhams (Auktion)",
        beschreibung=f"Auktion – Schätzwert {preis.get('estimateLow')}–{preis.get('estimateHigh')} {(l.get('currency') or {}).get('iso_code', '')}",
    )
