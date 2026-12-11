"""Seiten-Modul für Bilweb (Schweden – sammelt Autos schwedischer Händler).

robots.txt sperrt alle Adressen mit "?" (also das Blättern). Erlaubt sind /sok/<marke>/<modell>
und die Regionsseiten /sok/<marke>/<modell>/<län>-lan – darüber kommen mehr Autos zusammen.
Preise in SEK, Laufleistung in schwedischen Meilen (1 mil = 10 km).
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Teilergebnis, abrufen

NAME = "Bilweb (Schweden)"
KUERZEL = "bilweb"
BASIS = "https://www.bilweb.se"
LAEN = ("stockholms uppsala sodermanlands ostergotlands jonkopings kronobergs kalmar gotlands blekinge skane hallands "
        "vastra-gotalands varmlands orebro vastmanlands dalarnas gavleborgs vasternorrlands jamtlands vasterbottens norrbottens").split()


def _karten(h: str) -> dict:
    teile = re.split(r'data-vehicle-id="(\d+)"', h)
    return {nr: k[:9000] for nr, k in zip(teile[1::2], teile[2::2])}


def suchen(melde=print):
    # BMW: eigene Seiten je Motor (/sok/bmw/535, /sok/bmw/540) statt der ganzen 5er-Reihe
    modelle = ["535", "540"] if profile.FAMILIE == "bmw5" else [profile.F("modell")]
    alle, teil = [], None
    for modell in modelle:
        try:
            alle += _suchen(f"{BASIS}/sok/{profile.F('marke')}/{modell}", melde)
        except Teilergebnis as t:
            alle += t.funde
            teil = t
    if teil:
        raise Teilergebnis(teil.args[0], alle)
    return alle


def _suchen(pfad, melde):
    h = abrufen(pfad)
    g = re.search(r'data-total="(\d+)"', h)
    gesamt = int(g.group(1)) if g else 0
    karten = _karten(h)
    if gesamt > len(karten):
        for laen in LAEN:
            try:
                karten.update(_karten(abrufen(f"{pfad}/{laen}-lan")))
            except SeitenFehler:
                continue
            if len(karten) >= gesamt:
                break
    funde = {}
    for nr, k in karten.items():
        fz = _umwandeln(nr, k, h)
        if fz:
            funde[fz.schluessel] = fz
    melde(f"  {len(karten)} von {gesamt} Autos gelesen")
    if gesamt and len(karten) < gesamt * 0.9:
        raise Teilergebnis(f"nur {len(karten)} von {gesamt} erreichbar (Blättern ist gesperrt)", list(funde.values()))
    return list(funde.values())


def _t(m):
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).strip() if m else ""


def _umwandeln(nr: str, k: str, h: str):
    titel = " ".join(x for x in (_t(re.search(r"<h3[^>]*>(.*?)</h3>", k, re.S)),
                                 _t(re.search(r"<h3[^>]*>.*?</h3>\s*<p[^>]*>(.*?)</p>", k, re.S))) if x)
    spans = [_t(re.match(r"(.*)", s)) for s in re.findall(r'<span(?: class="tabular-nums")?>([^<]+)</span>', k)]
    jahr = next((s for s in spans if re.fullmatch(r"(19|20)\d\d", s)), "")
    mil = next((int(re.sub(r"\D", "", s)) for s in spans if s.endswith(" mil")), None)
    preis = re.search(r">\s*([\d  ]+)\s*kr\s*<", k)
    link = re.search(rf'href="(/[a-z-]+/[^"]*-{nr})"', h)
    bild = re.search(r'<img src="(https://cdn\.bilweb\.se/www/images/vehicles/[^"]+)"', k)
    haendler = re.search(r'data-dealer-name="([^"]+)"', k)
    ort = re.search(r'<p class="text-xs2 text-secondary truncate mt-0\.5">\s*<span>([^<,]+)', k)
    getriebe = "Automatik" if "Automatisk" in spans else "Schaltgetriebe" if "Manuell" in spans else ""
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr, titel=titel, link=BASIS + (link.group(1) if link else f"/sok/{profile.F('marke')}"),
        land_code="SE", preis=int(re.sub(r"\D", "", preis.group(1))) if preis else None, waehrung="SEK",
        km=mil * 10 if mil is not None else None, erstzulassung=jahr, modell=titel, getriebe=getriebe,
        fotos=[bild.group(1)] if bild else [], verkaeufer=html_lib.unescape(haendler.group(1)) if haendler else "Händler",
        ort=ort.group(1).strip() if ort else "",
    )
