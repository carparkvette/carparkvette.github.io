"""Seiten-Modul für Auto.bg (Bulgarien) – eigene Börse, nicht dieselbe wie mobile.bg / cars.bg.

Trefferseite /obiavi/avtomobili-dzhipove/<marke>/<modell>, 20 je Seite, Blättern mit /page/2.
Daten im Angular-Block <script id="ng-state"> (Eintrag "results:…" -> data.adverts).
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen, zahl_aus_text

NAME = "Auto.bg (Bulgarien)"
KUERZEL = "autobg"
FREITEXT = True   # BMW: je Motor eine eigene Modellseite (530, 535, 540, 550)
BASIS = "https://www.auto.bg"
WAEHRUNG = {"EUR": "EUR", "€": "EUR", "ЛВ": "BGN", "ЛВ.": "BGN", "USD": "USD", "$": "USD"}


def suchen(melde=print):
    pfad = f"{BASIS}/obiavi/avtomobili-dzhipove/{profile.F('marke')}/{profile.F('modell')}"
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 26):
        try:
            h = abrufen(pfad + (f"/page/{seite}" if seite > 1 else ""))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        m = re.search(r'<script id="ng-state" type="application/json">(.*?)</script>', h, re.S)
        if not m:
            raise SeitenFehler("auto.bg: Datenblock ng-state fehlt – Seite umgebaut?")
        d = json.loads(m.group(1))
        r = next((v.get("data") or {} for k, v in d.items() if k.startswith("results:")), {})
        liste = r.get("adverts") or []
        gesamt = r.get("adverts_count") or gesamt
        gelesen += len(liste)
        for a in liste:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        if not liste or seite >= (r.get("lastpage") or 1):
            break
    melde(f"  {gelesen} von {gesamt} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(a):
    preis_text = (a.get("price") or "").strip()
    einheit = (preis_text.split()[-1] if preis_text else "").upper()
    bild = a.get("pict") or ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a.get("seo_id") or a.get("ida"), titel=f"{a.get('title') or ''} {a.get('modification') or ''}".strip(),
        link=BASIS + (a.get("url") or ""), land_code="BG", preis=zahl_aus_text(preis_text),
        waehrung=WAEHRUNG.get(einheit, "EUR"), km=zahl_aus_text(a.get("km")), modelljahr=zahl_aus_text(a.get("year")),
        ort=a.get("locat") or "", beschreibung=f"{a.get('engine_type') or ''} · {a.get('modification') or ''}",
        fotos=["https:" + bild if bild.startswith("//") else bild] if bild else [], verkaeufer=a.get("house") or "")
