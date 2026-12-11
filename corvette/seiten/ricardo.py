"""Seiten-Modul für Ricardo (Schweiz – größter Online-Marktplatz, Auktionen und Sofortkauf).

Ricardo sperrte früher nach mehreren schnellen Abrufen. Darum: nur EINMAL AM TAG je Familie.
robots.txt erlaubt /de/s/<suchwort>/ nur ohne "?" – also nur die erste Ergebnisseite.
Daten kommen aus dem Next.js-Datenstrom ("articles":[...]).
"""
import json
import re
import urllib.parse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen, abrufen, bot_pruefung

NAME = "Ricardo (Schweiz, 1× täglich)"
KUERZEL = "ricardo"
EINMAL_AM_TAG = True
BASIS = "https://www.ricardo.ch"


def suchen(melde=print):
    woerter = ["bmw 535i", "bmw 540i"] if profile.FAMILIE == "bmw5" else [
        profile.F("modell") if profile.FAMILIE in ("corvette", "mustang") else f"{profile.F('marke')} {profile.F('modell')}"]
    funde, gelesen, gesamt = {}, 0, 0
    for n, wort in enumerate(woerter):
        try:
            h = abrufen(f"{BASIS}/de/s/{urllib.parse.quote(wort)}/", pause=20.0 if n else 0, versuche=1)
        except SeitenFehler as f:
            if not funde:
                raise Uebersprungen(f"heute gesperrt ({f}) – morgen wieder") from f
            raise Teilergebnis("Sperre – Rest morgen", list(funde.values())) from f
        if bot_pruefung(h):
            if not funde:
                raise Uebersprungen("Bot-Prüfung – heute nicht weiter")
            raise Teilergebnis("Bot-Prüfung – Rest morgen", list(funde.values()))
        s = "".join(json.loads('"' + m.group(1) + '"') for m in re.finditer(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', h))
        i = s.find('"articles":[')
        artikel = json.JSONDecoder().raw_decode(s, i + len('"articles":'))[0] if i >= 0 else []
        anzahl = re.search(r'"totalArticlesCount":(\d+)', s)
        gesamt += int(anzahl.group(1)) if anzahl else len(artikel)
        gelesen += len(artikel)
        for a in artikel:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {gelesen} von {gesamt} Angeboten gelesen (nur erste Seite)")
    if gesamt > gelesen:
        raise Teilergebnis("nur die erste Seite (1× täglich)", list(funde.values()))
    return list(funde.values())


def _umwandeln(a: dict):
    if a.get("productTypeKey") not in (None, "car"):
        return None
    slug = (a.get("image") or "").rstrip("/").rsplit("/", 1)[-1] or "artikel"
    versand = (a.get("shipping") or [{}])[0]
    auktion = a.get("hasAuction") and not a.get("hasBuyNow")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=a.get("title") or "" if (a.get("brand") or "").lower() in (a.get("title") or "").lower() else f"{a.get('brand') or ''} {a.get('title') or ''}".strip(),
        link=f"{BASIS}/de/a/{slug}-{a['id']}/", land_code="CH",
        preis=a.get("buyNowPrice") or a.get("bidPrice"), waehrung="CHF", modell=a.get("title") or "",
        fotos=[a["image"].replace("t_265x200", "t_1000x750")] if a.get("image") else [],
        ort=" ".join(x for x in (versand.get("zipCode"), versand.get("city")) if x), online_seit=a.get("startDate"),
        art="Auktion" if auktion else "", auktion_ende=a.get("endDate") if a.get("hasAuction") else "",
        beschreibung=("Auktion" if a.get("hasAuction") else "Sofortkauf") + f" · Gebote: {a.get('bidsCount', 0)}",
    )
