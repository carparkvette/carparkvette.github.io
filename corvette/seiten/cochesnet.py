"""Seiten-Modul für Coches.net (Spanien – größte Autobörse des Landes).

Coches.net zeigt nach mehreren schnellen Abrufen ein Captcha. Darum: nur EINMAL AM TAG je Familie
(siehe main.py), nur die erste Seite /<marke>/<modell>/segunda-mano/. Bei einer Bot-Prüfung
hört das Modul für heute auf – es wird nichts umgangen.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, Uebersprungen, abrufen, bot_pruefung

NAME = "Coches.net (Spanien, 1× täglich)"
KUERZEL = "cochesnet"
EINMAL_AM_TAG = True
BASIS = "https://www.coches.net"


def suchen(melde=print):
    try:
        h = abrufen(f"{BASIS}/{profile.F('marke')}/{profile.F('modell')}/segunda-mano/", versuche=1)
    except SeitenFehler as f:
        raise Uebersprungen(f"heute gesperrt ({f}) – morgen wieder") from f
    if bot_pruefung(h):
        raise Uebersprungen("Bot-Prüfung – heute nicht weiter")
    m = re.search(r'window\.__staticRouterHydrationData\s*=\s*JSON\.parse\("((?:[^"\\]|\\.)*)"\)', h)
    if not m:
        raise Uebersprungen("keine Daten in der Seite – heute nicht weiter")
    d = json.loads(json.loads('"' + m.group(1) + '"'))
    r = next((v.get("initialResults") for v in (d.get("loaderData") or {}).values()
              if isinstance(v, dict) and v.get("initialResults")), {}) or {}
    autos, gesamt = r.get("items") or [], r.get("totalResults") or 0
    funde = {}
    for a in autos:
        fz = _umwandeln(a)
        if fz:
            funde[fz.schluessel] = fz
    melde(f"  {len(autos)} von {gesamt} Anzeigen gelesen (nur erste Seite)")
    if gesamt > len(autos):
        raise Teilergebnis("nur die erste Seite (1× täglich)", list(funde.values()))
    return list(funde.values())


def _umwandeln(a: dict):
    if not a.get("id") or (a.get("offerType") or {}).get("id") not in (None, 0):
        return None
    ort = a.get("location") or {}
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=a.get("title") or "", link=BASIS + (a.get("url") or ""), land_code="ES",
        preis=a.get("price"), waehrung="EUR", km=a.get("km"), erstzulassung=str(a.get("year") or ""),
        modell=f"{a.get('make', '')} {a.get('model', '')}", ps=a.get("hp"),
        fotos=(a.get("photos") or [])[:40], verkaeufer="Händler" if a.get("isProfessional") else "Privat",
        ort=", ".join(x for x in (ort.get("cityLiteral"), ort.get("mainProvince")) if x), online_seit=a.get("creationDate"),
        beschreibung=f"{a.get('fuelType') or ''} · Garantie {a.get('warrantyMonths') or 0} Monate",
    )
