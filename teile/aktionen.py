"""Aktionen & Rabattcodes von der Startseite eines Shops lesen (Banner, Ankündigungsleiste).

Beispiele: "Use code HOLIDAY15 for 15% off", "Free shipping over $99", "Black Friday Sale – up to 20% off".
"""
import html as html_lib
import re

CODE = re.compile(r"(?i:\b(?:code|coupon|promo\s?code|gutschein(?:code)?|rabattcode|discount\s*code)\b)\s*[:\-–]?\s*[\"'“„»]?\s*([A-Z][A-Z0-9]{2,19})\b")
AKTION = re.compile(r"\d{1,2}\s?%\s*(?:off|rabatt|discount|sparen|günstiger)|\bsale\b|black\s*friday|cyber\s*monday|"
                    r"free\s*(?:ground\s*)?shipping|kostenlose[rn]?\s*versand|versandkostenfrei|gratis\s*versand|"
                    r"\bcode\b|coupon|gutschein|rabatt|clearance|ausverkauf|deal|promo", re.I)
NICHT_CODE = {"USD", "EUR", "GBP", "CAD", "FREE", "SALE", "SHOP", "HERE", "NOW", "THE", "AND", "FOR", "OFF", "YOUR",
              "ALL", "NEW", "GET", "USE", "CODE", "WITH", "AT", "CHECKOUT", "ONLY", "ORDER", "ORDERS"}


def _bloecke(html: str) -> list:
    """Kurze sichtbare Textstücke der Seite (ohne Skripte/Stile)."""
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", html)
    h = re.sub(r"(?i)<br\s*/?>", " ", h)
    teile = re.split(r"(?i)</?(?:div|p|li|a|span|h[1-6]|section|header|footer|button|strong|b|em|small|td|nav|ul)[^>]*>", h)
    erg = []
    for t in teile:
        t = " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", t)).split())
        if 6 <= len(t) <= 180:
            erg.append(t)
    return erg


def lesen(html: str) -> list:
    """Liste von {"text": ..., "code": ...} – höchstens 4 je Shop."""
    gefunden, gesehen = [], set()
    # Ankündigungsleisten zuerst (meist oben auf jeder Seite)
    leiste = re.findall(r'(?is)<[^>]+class="[^"]*(?:announcement|promo|top-?bar|banner|notice|marquee|ticker)[^"]*"[^>]*>(.*?)</(?:div|section|p|a)>', html)
    for text in [" ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", x)).split()) for x in leiste] + _bloecke(html):
        if not (6 <= len(text) <= 180) or not AKTION.search(text):
            continue
        if re.search(r"cookie|newsletter|sign\s*up|subscribe|anmelden|privacy|datenschutz|account|login|warranty|return|"
                     r"terms|conditions|agb|\bllc\b|away from|engine code|marketing|first order|erste[nr]? bestellung", text, re.I):
            continue
        # reine Menüpunkte ("Clearance", "Sale price", "Garage Sale") ohne Prozent/Code/Versand weglassen
        if len(text) < 28 and not re.search(r"\d\s?%|code|free\s*(?:ground\s*)?shipping|versand", text, re.I):
            continue
        schluessel = text.lower()[:60]
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        m = CODE.search(text)
        code = m.group(1) if m and m.group(1) not in NICHT_CODE else ""
        # echte Aktionen: Code, Prozent, Versand gratis, Sale-Wort
        if not (code or re.search(r"\d{1,2}\s?%|free\s*(?:ground\s*)?shipping|kostenlos|versandkostenfrei|black\s*friday|cyber|sale|clearance", text, re.I)):
            continue
        gefunden.append({"text": text, "code": code})
        if len(gefunden) >= 4:
            break
    # Einträge mit Code nach vorn
    return sorted(gefunden, key=lambda x: not x["code"])
