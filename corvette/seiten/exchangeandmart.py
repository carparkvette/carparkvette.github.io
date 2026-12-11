"""Seiten-Modul für Exchange and Mart (UK – Händlerbörse).

/used-cars-for-sale/<marke>/<modell>[/pageN] zeigt 10 Autos je Seite als result-item-Karten
(Preis, Jahr, Meilen, Kraftstoff). robots.txt erlaubt die Listen. Autos aus UK sind Rechtslenker.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "Exchange and Mart (UK)"
KUERZEL = "exchangeandmart"
BASIS = "https://www.exchangeandmart.co.uk"


def suchen(melde=print):
    pfad = f"{BASIS}/used-cars-for-sale/{profile.F('marke')}/{profile.F('modell')}"
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 40):
        try:
            h = abrufen(pfad + (f"/page{seite}" if seite > 1 else ""))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        g = re.search(r"of\s*<span>([\d,]+)</span>", h)
        gesamt = int(g.group(1).replace(",", "")) if g else 0
        karten = re.split(r'<div class="result-item" adid="', h)[1:]
        for k in karten:
            fz = _umwandeln(k[:6000])
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(karten)
        if not karten or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Autos gelesen")
    return list(funde.values())


def _feld(muster, k):
    m = re.search(muster, k, re.S)
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).strip() if m else ""


def _umwandeln(k: str):
    aid = re.match(r"(\d+)", k)
    if not aid:
        return None
    titel = " ".join(x for x in (_feld(r'class="ttl_mk">(.*?)</span>', k), _feld(r'class="ttl_md">(.*?)</span>', k),
                                 _feld(r'class="result-item__variant">(.*?)</div>', k)) if x)
    preis = re.search(r'class="price[^"]*"[^>]*>\s*£([\d,]+)', k)
    details = [html_lib.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r'class="key-details__item">(.*?)</p>', k, re.S)]
    jahr = next((d for d in details if re.fullmatch(r"(19|20)\d\d", d)), "")
    meilen = next((int(re.sub(r"\D", "", d)) for d in details if d.startswith("Mileage")), None)
    bild = re.search(r'data-mainimage="([^"]+)"', k)
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=aid.group(1), titel=titel, link=f"{BASIS}/ad/{aid.group(1)}", land_code="GB",
        preis=int(preis.group(1).replace(",", "")) if preis else None, waehrung="GBP", meilen=meilen,
        erstzulassung=jahr, modell=titel, fotos=[bild.group(1)] if bild else [],
        verkaeufer="Händler" if 'istrade="true"' in k[:200] else "Privat",
        beschreibung="Rechtslenker (UK) · " + " · ".join(details) + " · " + _feld(r'class="result-item__description[^"]*">(.*?)</div>', k),
    )
