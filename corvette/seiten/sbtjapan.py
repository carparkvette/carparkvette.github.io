"""Seiten-Modul für SBT Japan (Export-Händler, Tokio).

Suche: /used-cars/chevrolet/corvette?year__from=VON&year__to=BIS (20 pro Seite).
Jede Karte enthält als Text: "2007/9 CHEVROLET CORVETTE 96,420km Mileage … AT Transmission …
6,000cc Engine … Registration: 2007 / 9 Body Type: Coupe … Body color: BLUE
Inventory location: Chiba, JAPAN … Vehicle Price USD 19,110".
Die Jahreszahl ist die Erstzulassung (Registration), kein Modelljahr. Preise ab Hafen (FOB).
Foto: https://img.sbtjapan.com/dealercarphoto/<Stock-ID>/f.jpg
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "SBT Japan"
KUERZEL = "sbtjapan"
BASIS = "https://www.sbtjapan.com"
def _trenner():
    return f'vehicles-main-title" href="/used-cars/{profile.F("marke")}/{profile.F("modell")}/'
LAND = {"JAPAN": "JP", "UNITED KINGDOM": "GB", "UK": "GB", "THAILAND": "TH", "UNITED STATES": "US", "USA": "US",
        "KOREA": "KR", "UAE": "AE", "GERMANY": "DE"}


def suchen(melde=print):
    funde = {}
    for p in profile.aktive():
        von, bis = p.such_jahre
        gelesen = 0
        for seite in range(1, 10):
            url = f"{BASIS}/used-cars/{profile.F('marke')}/{profile.F('modell')}?year__from={von}&year__to={bis}" + (f"&page={seite}" if seite > 1 else "")
            try:
                t = abrufen(url)
            except SeitenFehler:
                if seite == 1:
                    raise
                break
            neu = 0
            for b in t.split(_trenner())[1:]:
                nr = re.match(r"([A-Z0-9]+)\"", b)
                if not nr or nr.group(1) in funde:
                    continue
                funde[nr.group(1)] = _umwandeln(nr.group(1), b)
                neu += 1
            gelesen += neu
            if neu < 20:
                break
        melde(f"  {von}–{bis}: {gelesen} Inserate gelesen")
    return [f for f in funde.values() if f]


def _umwandeln(nr: str, b: str):
    ende = b.find("Get an estimate")
    roh = b[: ende if ende > 0 else 30000]
    roh = re.sub(r"<(svg|script|style)[^>]*>.*?</\1>|<path[^>]*>", "", roh, flags=re.S)
    txt = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", roh))).strip()

    def feld(muster):
        m = re.search(muster, txt)
        return m.group(1).strip() if m else ""

    kopf = feld(r'^[^>]*>\s*((?:19|20)\d\d/\d{1,2} [^0-9]+?)\s+[\d,]+\s*km')
    jahr = re.match(r"((?:19|20)\d\d)/(\d{1,2})\s+(.*)", kopf)
    titel = (jahr.group(3) if jahr else kopf or profile.F("voll").upper()).title()
    km = feld(r"([\d,]+)\s*km Mileage")
    ccm = feld(r"([\d,]+)\s*cc Engine")
    getriebe = feld(r"\b(AT|MT|CVT)\s+Transmission")
    preis = feld(r"Vehicle Price USD ([\d,]+)")
    ort = feld(r"Inventory location:\s*([^:]+?)\s+(?:Saved|Add to|Vehicle Price)")
    land = LAND.get(ort.rsplit(",", 1)[-1].strip().upper(), "JP") if ort else "JP"
    karosserie = feld(r"Body Type:\s*(\w[\w ]*?)\s+Stock Id")
    farbe = feld(r"Body color:\s*([A-Z][A-Z ]*?)\s+Inventory")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr, titel=f"{titel} {karosserie}".strip(), link=f"{BASIS}/used-cars/{profile.F('marke')}/{profile.F('modell')}/{nr}",
        land_code=land, preis=int(preis.replace(",", "")) if preis else None, waehrung="USD",
        km=int(km.replace(",", "")) if km else None,
        erstzulassung=f"{int(jahr.group(2)):02d}/{jahr.group(1)}" if jahr else "",
        ort=ort.rsplit(",", 1)[0].title() if ort else "", modell=titel,
        hubraum=round(int(ccm.replace(",", "")) / 1000, 1) if ccm else None,
        getriebe={"AT": "Automatik", "MT": "Schaltgetriebe"}.get(getriebe, ""), farbe=farbe.title(),
        beschreibung=txt[:600], fotos=[f"https://img.sbtjapan.com/dealercarphoto/{nr}/f.jpg?imwidth=640"],
        verkaeufer="SBT Japan (Export, Preis ab Hafen)",
    )
