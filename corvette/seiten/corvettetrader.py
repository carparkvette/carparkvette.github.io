"""Seiten-Modul für CorvetteTrader.com (USA – private Kleinanzeigen nur für Corvettes).

Je Baujahr-Gruppe eine Liste (corvettes1997.htm = C5, corvettes2005.htm = C6, corvettes2014.htm = C7);
jedes Inserat ist eine kleine Seite ads/<jahr>corvette<staat><nr>.htm mit Text, Preis und Fotos.
Keine robots.txt (404) – alles erlaubt.
"""
import html as html_lib
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import abrufen, Uebersprungen

NAME = "Corvette Trader (USA)"
KUERZEL = "corvettetrader"
BASIS = "https://www.corvettetrader.com/"
LISTEN = {"c5": "corvettes1997.htm", "c6": "corvettes2005.htm", "c7z06": "corvettes2014.htm"}


def suchen(melde=print):
    if profile.FAMILIE != "corvette":
        raise Uebersprungen("Corvette Trader: nur Corvettes")
    funde, gelesen = {}, 0
    for p in profile.aktive():
        liste = LISTEN.get(p.id)
        if not liste:
            continue
        h = abrufen(BASIS + liste)
        for ad in dict.fromkeys(re.findall(r'href="(ads/[^"]+\.htm)"', h)):
            try:
                fz = _umwandeln(ad, abrufen(BASIS + ad))
            except Exception as e:  # noqa: BLE001 – ein kaputtes Inserat soll die Seite nicht stoppen
                melde(f"  {ad}: {e}")
                continue
            gelesen += 1
            if fz:
                funde[fz.schluessel] = fz
    melde(f"  {gelesen} Anzeigen gelesen")
    return list(funde.values())


def _umwandeln(ad: str, h: str):
    ohne = re.sub(r"<(script|style)\b.*?</\1>", " ", h, flags=re.S | re.I)
    t = html_lib.unescape(re.sub(r"<[^>]+>", " ", ohne.replace("&nbsp;", " ")))
    t = re.sub(r"\s+", " ", t)
    if "CORVETTE SPECS" in t:
        t = t[t.find("CORVETTE SPECS") + 14:]
    else:
        kopf = re.search(r"\b(?:19|20)\d\d\s+CORVETTE\b", t)
        t = t[kopf.start():] if kopf else t
    t = t.split("Copyright")[0].strip()
    j = re.match(r"ads/((?:19|20)\d\d)corvette", ad) or re.search(r"\b((?:19|20)\d\d)\s+CORVETTE", t)
    if not j:
        return None
    jahr = int(j.group(1))
    staat = re.search(r"ads/\d{4}corvette([a-z]+?)\d+\.htm", ad)
    # Kontakt (Name/Telefon) gehört nicht auf unsere Seite – Text davor abschneiden
    text = re.split(r"\b(?:contact|call|text|phone|email)\b|\d{3}[-. )]+\d{3}[-. ]\d{4}", t, maxsplit=1, flags=re.I)[0].strip()
    preis = re.search(r"\$\s?([\d,]{4,})", t)
    meilen = re.search(r"([\d,]{2,})\s*(?:k\s*)?(?:actual\s+|original\s+)?(?:mi\b|miles)", t, re.I)
    m = int(meilen.group(1).replace(",", "")) if meilen else None
    if m is not None and m < 1000 and re.search(r"[\d,]+\s*k\s*(?:mi|miles)", meilen.group(0), re.I):
        m *= 1000
    # Modell nur aus dem Anfang des Textes ("2015 Z51 … Z06-Felgen" ist keine Z06)
    zusatz = re.search(r"\b(Z0?6|ZO6|ZR1|Grand Sport)\b(?!\s*(?:style|wheels?|rims?|felgen|spoiler|replica))", t[:160], re.I) or re.search(r"\b(Stingray|Convertible|Coupe|Targa)\b", t, re.I)
    titel = f"{jahr} Chevrolet Corvette" + (f" {zusatz.group(1).replace('ZO6', 'Z06').replace('Z6', 'Z06')}" if zusatz else "")
    fotos = [BASIS + x.lstrip("./") for x in re.findall(r'<img[^>]+src="([^"]*pictures/[^"]+)"', h)]
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=ad[4:-4], titel=titel, link=BASIS + ad, land_code="US",
        preis=int(preis.group(1).replace(",", "")) if preis else None, waehrung="USD", meilen=m,
        modelljahr=jahr, modell="Chevrolet Corvette", beschreibung=text[:3000], fotos=fotos[:30],
        ort=staat.group(1).title() if staat else "", verkaeufer="Privat",
    )
