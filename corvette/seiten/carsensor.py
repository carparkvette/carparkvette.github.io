"""Seiten-Modul für CarSensor (Japan, größte Gebrauchtwagen-Börse – auf Japanisch).

Achtung: Das sind Händler IN Japan, die normalerweise nicht exportieren.
Kaufen geht über einen Export-Vermittler (siehe Links "Japan & Exportbörsen").

Liste: /usedcar/bCH/s010/index.html (30 pro Seite), weitere: index2.html, index3.html …
Wichtige japanische Wörter:
  コルベット = Corvette, 年式 = Jahr (Erstzulassung), 走行距離 = Kilometer ("1.1 万km" = 11.000 km),
  車両本体価格 = Fahrzeugpreis in 万円 (× 10.000 Yen), 排気量 = Hubraum, ミッション = Getriebe,
  修復歴 = Unfallschaden (あり = ja, なし = nein)
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Uebersprungen, abrufen

NAME = "CarSensor (Japan)"
KUERZEL = "carsensor"
BASIS = "https://www.carsensor.net"
LISTE = BASIS + "/usedcar/bCH/s010/"
WOERTER = [("コルベット", "Corvette"), ("グランドスポーツ", "Grand Sport"), ("グランスポーツ", "Grand Sport"),
           ("コンバーチブル", "Convertible"), ("クーペ", "Coupe"), ("スティングレイ", "Stingray"),
           ("ベースグレード", "Base"), ("&nbsp;", " ")]
PRAEFEKTUR = {"北海道": "Hokkaido", "青森": "Aomori", "岩手": "Iwate", "宮城": "Miyagi", "秋田": "Akita", "山形": "Yamagata",
              "福島": "Fukushima", "茨城": "Ibaraki", "栃木": "Tochigi", "群馬": "Gunma", "埼玉": "Saitama", "千葉": "Chiba",
              "東京": "Tokio", "神奈川": "Kanagawa", "新潟": "Niigata", "富山": "Toyama", "石川": "Ishikawa", "福井": "Fukui",
              "山梨": "Yamanashi", "長野": "Nagano", "岐阜": "Gifu", "静岡": "Shizuoka", "愛知": "Aichi", "三重": "Mie",
              "滋賀": "Shiga", "京都": "Kyoto", "大阪": "Osaka", "兵庫": "Hyogo", "奈良": "Nara", "和歌山": "Wakayama",
              "鳥取": "Tottori", "島根": "Shimane", "岡山": "Okayama", "広島": "Hiroshima", "山口": "Yamaguchi",
              "徳島": "Tokushima", "香川": "Kagawa", "愛媛": "Ehime", "高知": "Kochi", "福岡": "Fukuoka", "佐賀": "Saga",
              "長崎": "Nagasaki", "熊本": "Kumamoto", "大分": "Oita", "宮崎": "Miyazaki", "鹿児島": "Kagoshima", "沖縄": "Okinawa"}


def _praefektur(s: str) -> str:
    for jp, de in PRAEFEKTUR.items():
        if s.startswith(jp):
            return de
    return s


def suchen(melde=print):
    if profile.FAMILIE not in (None, "corvette"):
        raise Uebersprungen("CarSensor: nur für die Corvette eingerichtet")
    funde, gesamt = {}, None
    for seite in range(1, 30):
        try:
            t = abrufen(LISTE + ("index.html" if seite == 1 else f"index{seite}.html"))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        if gesamt is None:
            m = re.search(r"中古車を([\d,]+)台掲載中", t)
            gesamt = int(m.group(1).replace(",", "")) if m else 0
        neu = 0
        for b in t.split("cassetteWrap js-mainCassette")[1:]:
            nr = re.search(r"/usedcar/detail/([A-Z0-9]+)/index\.html", b)
            if not nr or nr.group(1) in funde:
                continue
            funde[nr.group(1)] = _umwandeln(nr.group(1), b)
            neu += 1
        if not neu or len(funde) >= (gesamt or 10 ** 6):
            break
    melde(f"  {len(funde)} von {gesamt} Corvette-Inseraten gelesen")
    if gesamt and len(funde) < gesamt * 0.9:
        raise SeitenFehler(f"CarSensor: nur {len(funde)} von {gesamt} gelesen")
    return [f for f in funde.values() if f]


def _uebersetzen(s: str) -> str:
    for jp, de in WOERTER:
        s = s.replace(jp, de)
    return re.sub(r"\s+", " ", s).strip()


def _wert(titel, b):
    m = re.search(rf'specList__title[^"]*">\s*{titel}\s*</[^>]+>\s*<[^>]*specList__data[^"]*">(.*?)</(?:dd|div|p)>', b, re.S)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip() if m else ""


def _umwandeln(nr: str, b: str):
    titel_m = re.search(r'cassetteMain__link[^>]*>(.*?)</a>', b, re.S)
    titel_jp = html_lib.unescape(re.sub(r"<[^>]+>", " ", titel_m.group(1))) if titel_m else "コルベット"
    titel = _uebersetzen(titel_jp)
    if not titel.lower().startswith("corvette"):
        titel = "Corvette " + titel
    # Titel: nur die lateinischen Wörter am Anfang (danach folgt meist japanischer Werbetext des Händlers)
    woerter = []
    for w in titel.split():
        if re.search(r"[\u3000-\u9fff\uff00-\uffef]", w) or len(woerter) >= 6:
            break
        woerter.append(w)
    kurz = " ".join(woerter) or "Corvette"
    preis = re.search(r'basePrice__mainPriceNum">\s*([\d,]+)\s*</span>\s*(?:<span class="basePrice__subPriceNum">\s*\.(\d)\s*</span>)?', b)
    yen = (int(preis.group(1).replace(",", "")) * 10000 + int(preis.group(2) or 0) * 1000) if preis else None
    jahr = re.search(r"((?:19|20)\d\d)", _wert("年式", b))
    km_text = _wert("走行距離", b)
    km = None
    m = re.search(r"([\d.]+)\s*万km", km_text)
    if m:
        km = round(float(m.group(1)) * 10000)
    else:
        m = re.search(r"([\d,]+)\s*km", km_text)
        km = int(m.group(1).replace(",", "")) if m else None
    ccm = re.search(r"(\d{4})", _wert("排気量", b))
    mission = _wert("ミッション", b)
    getriebe = ("Automatik" if re.search(r"\d\s*AT|AT$|^AT|オートマ", mission)
                else "Schaltgetriebe" if re.search(r"MT|マニュアル", mission) else "")
    unfall = _wert("修復歴", b)
    ort_m = re.search(r'cassetteSub__area">(.*?)</', b, re.S)
    bild = re.search(r'(?:data-original|src)="((?:https?:)?//ccsrpcma\.carsensor\.net/[^"]+)"', b)
    haendler = re.search(r'cassetteSub__shop".*?>([^<>]{3,60})</a>', b, re.S)
    text = re.search(r'cassetteMain__subText">(.*?)</', b, re.S)
    beschreibung = f"{titel} | " + (html_lib.unescape(text.group(1)).strip() if text else "") + \
        (" | Unfallschaden (修復歴あり)" if "あり" in unfall else "")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=nr, titel=kurz, link=f"{BASIS}/usedcar/detail/{nr}/index.html",
        land_code="JP", preis=yen, waehrung="JPY", km=km, erstzulassung=jahr.group(1) if jahr else "",
        ort=_praefektur(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", ort_m.group(1))).strip()) if ort_m else "", modell=kurz,
        hubraum=round(int(ccm.group(1)) / 1000, 1) if ccm else None, getriebe=getriebe,
        beschreibung=beschreibung, schaden="Unfallschaden" if "あり" in unfall else "",
        fotos=["https:" + bild.group(1) if bild.group(1).startswith("//") else bild.group(1)] if bild else [],
        verkaeufer=(html_lib.unescape(haendler.group(1)).strip() if haendler else "Händler") + " (Japan – Kauf über Export-Vermittler)",
    )
