"""Seiten-Modul für ss.com (Lettland) – die größte Kleinanzeigen-Seite im Baltikum.

Die Kategorie Chevrolet → Corvette ist eine einfache HTML-Tabelle
(Zeilen <tr id="tr_…">: Text, Baujahr, Hubraum, km in Tausend, Preis).
Weitere Seiten heißen page2.html, page3.html …
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "ss.com"
KUERZEL = "sscom"
FREITEXT = True   # bei BMW: je eine Suche für 535 und 540
def _basis():
    return f"https://www.ss.com/lv/transport/cars/{profile.F('marke')}/{profile.F('modell')}/"


def suchen(melde=print):
    funde = {}
    for seite in range(1, 15):
        url = _basis() if seite == 1 else f"{_basis()}page{seite}.html"
        seitencode = abrufen(url)
        neu = 0
        for zeile in re.findall(r'<tr id="tr_\d+".*?</tr>', seitencode, re.S):
            fz_id, fz = _umwandeln(zeile)
            if fz_id and fz_id not in funde:
                funde[fz_id] = fz
                neu += 1
        # ss.com zeigt bei zu hoher Seitenzahl wieder Seite 1 – dann gibt es nichts Neues
        if not neu or f"page{seite + 1}.html" not in seitencode:
            break
    melde(f"  {len(funde)} Anzeigen gelesen")
    return [fz for fz in funde.values() if fz]


def _umwandeln(zeile: str):
    m_id = re.search(r'id="tr_(\d+)"', zeile)
    m_link = re.search(r'href="(/msg/[^"]+)"', zeile)
    if not m_id or not m_link:
        return None, None
    text = re.search(r'class="am"[^>]*>(.*?)</a>', zeile, re.S)
    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", text.group(1))) if text else ""
    text = re.sub(r"\s+", " ", text).strip()
    zellen = [re.sub(r"<[^>]+>|\s+", " ", z).strip()
              for z in re.findall(r'<td class="msga2-[or] pp6"[^>]*>(.*?)</td>', zeile, re.S)]
    jahr = zellen[0] if zellen else ""
    km = None
    if len(zellen) > 2:
        m = re.search(r"([\d.,]+)\s*tūkst", zellen[2])
        if m:
            km = round(float(m.group(1).replace(",", ".")) * 1000)
    preis = None
    if len(zellen) > 3:
        ziffern = re.sub(r"[^\d]", "", zellen[3])
        preis = int(ziffern) if ziffern else None
    foto = re.search(r'<img src="([^"]+)"', zeile)
    foto = foto.group(1).replace(".th2.", ".800.") if foto else ""
    hubraum = zellen[1] if len(zellen) > 1 else ""
    return m_id.group(1), fahrzeug_bauen(
        quelle=KUERZEL, quell_id=m_id.group(1),
        titel=f"{profile.F('voll')} {jahr} {hubraum}".strip(),
        link="https://www.ss.com" + m_link.group(1), land_code="LV",
        preis=preis, waehrung="EUR", km=km, ort="Lettland",
        erstzulassung=jahr, modell=profile.F("voll"), beschreibung=text,
        fotos=[foto] if foto else [],
    )
