"""Seiten-Modul für Goo-net Exchange (englische Export-Seite von Goo-net, Japan).

Liste: /usedcars/CHEVROLET/CORVETTE/ (20 pro Seite), weitere Seiten index-2.html, index-3.html …
Jedes Auto: Link /usedcars/CHEVROLET/CHEVROLET_CORVETTE/<Nummer>/, Titel, Ort ("Saitama Japan"),
Preis "Car Price (FOB)" in Yen und eine Zeile wie "2005.06 WHITE II 97,997 km 6000cc Left AT".
Die Jahreszahl ist die japanische Erstzulassung (Jahr.Monat).
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "Goo-net Exchange (Japan)"
KUERZEL = "goonetex"
BASIS = "https://www.goo-net-exchange.com"
def _liste():
    return BASIS + f"/usedcars/{profile.F('MARKE')}/{profile.F('MODELL')}/"


def suchen(melde=print):
    funde, gelesen = {}, 0
    for seite in range(1, 30):
        try:
            t = abrufen(_liste() if seite == 1 else f"{_liste()}index-{seite}.html")
        except SeitenFehler:
            if seite == 1:
                raise
            break
        bloecke = t.split('class="spread_link_new_tab"')[1:]
        neu = 0
        for b in bloecke:
            nr = re.search(r'/usedcars/' + profile.F('MARKE') + '/(?:' + profile.F('MARKE') + '_)?' + profile.F('MODELL') + r'/(\d{10,})/', b)
            if not nr or nr.group(1) in funde:
                continue
            funde[nr.group(1)] = _umwandeln(nr.group(1), b)
            neu += 1
        gelesen += neu
        if not neu or f"index-{seite + 1}.html" not in t:
            break
    melde(f"  {gelesen} Corvette-Inserate gelesen")
    return [f for f in funde.values() if f]


def _text(muster, b):
    m = re.search(muster, b, re.S)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip() if m else ""


def _umwandeln(nr: str, b: str):
    b = b[:6000]
    titel = _text(r'class="title">(.*?)</h3>', b).replace(profile.F("MARKE") + " " + profile.F("MARKE"), profile.F("MARKE"))
    ort = _text(r'class="location">(.*?)</p>', b)
    preis_text = _text(r'class="car-price-frame car-price">(.*?)</', b) or _text(r'Car Price \(FOB\)(.*?)Estimated', b)
    zahl = re.sub(r"[^\d]", "", preis_text)
    waehrung = "JPY" if "¥" in preis_text else "USD" if "$" in preis_text else ""
    details = _text(r'class="details">(.*?)</(?:div|ul)>', b)
    ez = re.search(r"^\s*((?:19|20)\d\d)(?:\.(\d\d))?\b", details)
    km = re.search(r"([\d,]+)\s*km", details)
    ccm = re.search(r"(\d{4})\s*cc", details)
    getriebe = "Automatik" if re.search(r"\bAT\b", details) else "Schaltgetriebe" if re.search(r"\bMT\b", details) else ""
    bild = re.search(r'data-src="(https://picture\d*\.goo-net\.com/[^"]+)"', b)
    titel = titel.title()   # Jahr NICHT in den Titel: es ist die japanische Erstzulassung, kein Modelljahr
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr, titel=titel, link=f"{BASIS}/usedcars/{profile.F('MARKE')}/{'CHEVROLET_' if profile.F('MARKE') == 'CHEVROLET' else ''}{profile.F('MODELL')}/{nr}/",
        land_code="JP", preis=int(zahl) if zahl and waehrung else None, waehrung=waehrung or "JPY",
        km=int(km.group(1).replace(",", "")) if km else None,
        erstzulassung=(f"{ez.group(2)}/{ez.group(1)}" if ez.group(2) else ez.group(1)) if ez else "", ort=ort.replace(" Japan", ""),
        modell=titel, hubraum=round(int(ccm.group(1)) / 1000, 1) if ccm else None,
        beschreibung=details, fotos=[bild.group(1)] if bild else [], getriebe=getriebe,
        verkaeufer="Händler in Japan (Export, Preis ab Hafen)",
    )
