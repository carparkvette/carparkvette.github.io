"""Seiten-Modul für Mobile.bg (Bulgarien) – die größte Autobörse Bulgariens.

Die Seite ist in windows-1251 kodiert. Jedes Inserat ist ein <div class="item …">
mit Titel, Preis, Merkmalen (<div class="params">: Datum, km, Farbe, PS, Getriebe …),
Text und Ort. Weitere Seiten: …/corvette/p-2, p-3 …
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen

NAME = "Mobile.bg"
KUERZEL = "mobilebg"
FREITEXT = True   # bei BMW: je eine Suche für 535 und 540
def _basis():
    return f"https://www.mobile.bg/obiavi/avtomobili-dzhipove/{profile.F('marke')}/{profile.F('modell')}"

FARBEN = {"Червен": "Rot", "Черен": "Schwarz", "Бял": "Weiß", "Сребърен": "Silber", "Сив": "Grau",
          "Тъмно сив": "Grau", "Син": "Blau", "Тъмно син": "Blau", "Жълт": "Gelb", "Зелен": "Grün",
          "Оранжев": "Orange", "Лилав": "Lila", "Бежов": "Beige", "Златист": "Gold", "Кафяв": "Braun",
          "Бордо": "Rot", "Перла": "Weiß"}


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<br\s*/?>|<[^>]+>", " ", s))).strip()


def suchen(melde=print):
    funde, gesamt = {}, None
    for seite in range(1, 20):
        url = _basis() if seite == 1 else f"{_basis()}/p-{seite}"
        code = abrufen(url, als_text=False).decode("cp1251", errors="replace")
        if gesamt is None:
            m = re.search(r"»\s*(\d+)\s*«\s*предложения", code)
            gesamt = int(m.group(1)) if m else None
        teile = re.split(r'<div class="item [^"]*" id="ida', code)[1:]
        neu = 0
        for teil in teile:
            fz_id = re.match(r"(\d+)", teil)
            if fz_id and fz_id.group(1) not in funde:
                funde[fz_id.group(1)] = _umwandeln(fz_id.group(1), teil)
                neu += 1
        if not neu or f"/p-{seite + 1}" not in code:
            break
    melde(f"  {len(funde)} von {gesamt or '?'} Anzeigen gelesen")
    return [fz for fz in funde.values() if fz]


def _umwandeln(fz_id: str, teil: str):
    teil = teil.split('<div class="links">')[0]
    titel = re.search(r'class="title[^"]*">(.*?)</a>', teil, re.S)
    link = re.search(r'href="(//www\.mobile\.bg/obiava-[^"]+)"', teil)
    preis_text = re.search(r'<div class="price[^"]*">\s*<div>(.*?)</div>', teil, re.S)
    params = [_text(p) for p in re.findall(r"<span>(.*?)</span>", (re.search(
        r'<div class="params">(.*?)</div>', teil, re.S) or [None, ""])[1], re.S)]
    info = re.search(r'<div class="info">(.*?)</div>', teil, re.S)
    ort = re.search(r'<div class="location">(.*?)</div>', teil, re.S)
    name = re.search(r'<div class="name">(.*?)</div>', teil, re.S)
    foto = re.search(r'<img src="([^"]+photosorg[^"]+)" class="pic"', teil)

    preis, waehrung = None, "EUR"
    if preis_text:
        p = _text(preis_text.group(1))
        ziffern = re.sub(r"[^\d]", "", p.split(".")[0] if "лв" in p else p)
        preis = int(ziffern) if ziffern else None
        waehrung = "BGN" if "лв" in p else ("USD" if "$" in p else "EUR")
    km = jahr = ps = None
    farbe = getriebe = ""
    for p in params:
        if re.search(r"\bкм\b", p):
            km = int(re.sub(r"[^\d]", "", p) or 0) or None
        elif re.search(r"(19|20)\d\d\s*г", p):
            jahr = re.search(r"(19|20)\d\d", p).group(0)
        elif "к.с." in p:
            ps = int(re.sub(r"[^\d]", "", p) or 0) or None
        elif p in FARBEN:
            farbe = FARBEN[p]
        elif p.startswith("Автоматич") or p.startswith("Ръчна"):
            getriebe = "Automatik" if p.startswith("Автоматич") else "Schaltgetriebe"
    ort_text = _text(ort.group(1)) if ort else ""
    # Importhändler bieten Autos an, die noch in Übersee stehen ("Намира се в Канада/САЩ")
    land = "CA" if "Канада" in ort_text else ("US" if "САЩ" in ort_text else "BG")
    foto_url = ("https:" + foto.group(1)) if foto and foto.group(1).startswith("//") else (foto.group(1) if foto else "")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=fz_id, titel=_text(titel.group(1)) if titel else profile.F("voll"),
        link="https:" + link.group(1) if link else _basis(), land_code=land,
        preis=preis, waehrung=waehrung, km=km, ort=ort_text.replace("Намира се в ", "steht noch in ").replace("Канада", "Kanada (Import über Bulgarien)").replace("САЩ", "USA (Import über Bulgarien)"),
        erstzulassung=jahr or "", modell=profile.F("voll"),
        beschreibung=(" · ".join(params) + " · " + _text(info.group(1))) if info else " · ".join(params),
        fotos=[foto_url] if foto_url else [], verkaeufer=_text(name.group(1)) if name else "",
        ps=ps, getriebe=getriebe, farbe=farbe,
    )
