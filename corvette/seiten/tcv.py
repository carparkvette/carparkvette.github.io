"""Seiten-Modul für TCV (früher tradecarview) – Japans Export-Börse für Gebrauchtwagen.

Suche: /used_car/chevrolet/corvette/?fid=VON&jid=BIS (Erstzulassungsjahr), weitere Seiten mit &pn=2 …
Jedes Auto ist ein Block mit data-car-id. Preise sind FOB-Preise in US-Dollar
(= Preis im japanischen Hafen, ohne Schiff). Händler sitzen fast immer in Japan.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "TCV (Japan)"
KUERZEL = "tcv"
BASIS = "https://www.tc-v.com"
# Ländercodes der Händler-Flagge (ISO-Nummern)
FLAGGEN = {"392": "JP", "840": "US", "410": "KR", "784": "AE", "826": "GB", "764": "TH", "036": "AU", "554": "NZ"}


def suchen(melde=print):
    funde = {}
    for p in profile.aktive():
        von, bis = p.such_jahre
        gelesen = 0
        for seite in range(1, 20):
            url = f"{BASIS}/used_car/{profile.F('marke')}/{profile.F('modell')}/?fid={von}&jid={bis}" + (f"&pn={seite}" if seite > 1 else "")
            try:
                t = abrufen(url)
            except SeitenFehler:
                if seite == 1:
                    raise
                break  # Seite gibt es nicht mehr (404) -> fertig
            bloecke = t.split("data-car-index=")[1:]
            if not bloecke:
                break
            neu = 0
            for b in bloecke:
                fz = _umwandeln(b)
                if fz and fz.schluessel not in funde:
                    funde[fz.schluessel] = fz
                    neu += 1
            gelesen += len(bloecke)
            if len(bloecke) < 20 or not neu:
                break
        melde(f"  {von}–{bis}: {gelesen} Inserate gelesen")
    return list(funde.values())


def _text(muster, b):
    m = re.search(muster, b, re.S)
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).strip() if m else ""


def _box(titel, b):
    return _text(rf'box__title">{titel}</div><div class="box__body[^"]*">(.*?)</div>', b)


def _umwandeln(b: str):
    nr = re.search(r'/used_car/' + profile.F('marke') + '/' + profile.F('modell') + r'/(\d+)/', b)
    if not nr:
        return None
    jahr = _text(r'title__title-year">(.*?)</span>', b) or _text(r'title__year">(.*?)</span>', b)
    modell = _text(r'title__title-model">(.*?)</span>', b) or profile.F("Modell")
    zusatz = _text(r'title-wrap__sub">(.*?)</div>', b)
    grade = _text(r'grade-wrap__grade">(.*?)</p>', b).replace("グランスポーツ", "Grand Sport")
    preis_text = _box("FOB Price", b)
    preis = re.sub(r"[^\d]", "", preis_text) if "US$" in preis_text else ""
    km = re.sub(r"[^\d]", "", _box("Mileage", b))
    ccm = re.sub(r"[^\d]", "", _box("Engine Capacity", b))
    tags = re.findall(r'inner__opption-tag">([^<]*)<', b)
    getriebe = "Automatik" if "AT" in tags else "Schaltgetriebe" if "MT" in tags else ""
    bild = re.search(r'src="(https://www\.tc-v\.com/cdn/trade/[^"?]+)', b)
    flagge = re.search(r'symbol-flags[^"]*#(\d{3})"', b)
    land = FLAGGEN.get(flagge.group(1), "JP") if flagge else "JP"
    titel = f"{jahr} {profile.F('Marke')} {modell}".strip()
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr.group(1), titel=titel, link=f"{BASIS}/used_car/{profile.F('marke')}/{profile.F('modell')}/{nr.group(1)}/",
        land_code=land, preis=int(preis) if preis else None, waehrung="USD",
        km=int(km) if km else None, erstzulassung=jahr if jahr.isdigit() else "",
        modell=f"{profile.F('Marke')} {modell} {grade} {zusatz}", hubraum=round(int(ccm) / 1000, 1) if ccm else None,
        beschreibung=" ".join(tags), fotos=[bild.group(1)] if bild else [], getriebe=getriebe,
        verkaeufer=(_text(r'dealer-name">(.*?)<', b) or "Exporthändler") + " (Japan-Export, Preis ab Hafen)",
    )
