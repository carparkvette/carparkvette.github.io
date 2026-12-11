"""Seiten-Modul für mobile.de – über die E-Mails des mobile.de-Suchauftrags.

mobile.de sperrt Programme (403). Erlaubt und vorgesehen ist aber der kostenlose
"Suchauftrag": mobile.de schickt neue Inserate per E-Mail. Dieses Modul liest diese
E-Mails aus deinem Gmail-Postfach (mit dem App-Passwort aus mail_zugang.txt, nur lesend)
und holt daraus die Autos.

Weil das Programm mobile.de selbst nicht abrufen kann, weiß es nicht, wann ein Inserat
verschwindet. Taucht ein Auto 30 Tage lang in keiner E-Mail mehr auf, gilt es als
"vermutlich nicht mehr online".
"""
import email
import html as html_lib
import imaplib
import re
from datetime import datetime, timedelta
from email.header import decode_header
from urllib.parse import parse_qs, unquote, urlparse

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, Uebersprungen

NAME = "mobile.de (E-Mail-Suchauftrag)"
KUERZEL = "mobilede"
TAGE_ZURUECK = 30


def _text(s: str) -> str:
    s = re.sub(r"<(br|/p|/div|/td|/tr|/li)[^>]*>", "\n", s, flags=re.I)
    s = html_lib.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"[ \t\xa0]+", " ", s)


def _inserat_id(link: str) -> str:
    """Findet die Inserats-Nummer in einem (evtl. verpackten Tracking-)Link."""
    link = html_lib.unescape(link)
    for _ in range(3):   # Tracking-Links enthalten das Ziel oft verschlüsselt als Parameter
        m = re.search(r"mobile\.de[^\s\"']*?(?:details\.html\?(?:[^\"'\s]*?&)?id=|/fahrzeuge/details/|/auto-inserat/[^/]+/)(\d{6,})", link)
        if m:
            return m.group(1)
        teile = parse_qs(urlparse(link).query)
        ziel = next((v[0] for v in teile.values() if v and "mobile.de" in unquote(v[0])), None)
        if not ziel:
            break
        link = unquote(ziel)
    m = re.search(r"[?&](?:id|adId|ad_id|classifiedId)=(\d{6,})", unquote(link))
    if m and "mobile" in link:
        return m.group(1)
    # neueres Format: …mobile.de/…/<titel>-<id>.html oder /inserat/<id>
    m = re.search(r"mobile\.de/[^\s\"']*?(?:[/-])(\d{8,10})(?:\.html|[/?#&]|$)", unquote(link))
    return m.group(1) if m else ""


def _diagnose(betreff: str, html: str) -> str:
    """Kurzbeschreibung einer Mail ohne persönliche Daten (Ziffern unkenntlich) – für das öffentliche Protokoll."""
    hosts = {}
    for link in re.findall(r'<a[^>]+href="([^"]+)"', html, re.I):
        u = urlparse(html_lib.unescape(link))
        muster = f"{u.netloc}{re.sub(r'[0-9a-f]{6,}|\d+', '#', u.path)[:50]}"
        hosts[muster] = hosts.get(muster, 0) + 1
    top = sorted(hosts.items(), key=lambda x: -x[1])[:6]
    return f"Betreff „{re.sub(r'\d', '#', betreff)[:70]}“, {len(html)} Zeichen, Links: " + ", ".join(f"{m}×{n}" for m, n in top)


def _html_der_mail(nachricht) -> str:
    for teil in nachricht.walk():
        if teil.get_content_type() == "text/html":
            roh = teil.get_payload(decode=True) or b""
            return roh.decode(teil.get_content_charset() or "utf-8", errors="replace")
    return ""


def autos_aus_mail(html: str, datum: str) -> list[dict]:
    """Zerlegt eine Suchauftrags-E-Mail in einzelne Autos."""
    links = [(m.start(), m.group(1)) for m in re.finditer(r'<a[^>]+href="([^"]+)"', html, re.I)]
    treffer = []
    for pos, link in links:
        nr = _inserat_id(link)
        if nr and (not treffer or treffer[-1][1] != nr):
            treffer.append((pos, nr))
    autos = {}
    for i, (pos, nr) in enumerate(treffer):
        ende = next((p for p, n in treffer[i + 1:] if n != nr), len(html))
        block = html[pos:ende]
        text = _text(block)
        zeilen = [z.strip() for z in text.split("\n") if z.strip()]
        titel = next((z for z in zeilen if re.search(profile.F("titel") + "|" + profile.F("marke"), z, re.I)), "")
        bild = re.search(r'<img[^>]+src="(https://[^"]+)"', block, re.I)
        preis = re.search(r"(\d{1,3}(?:[.\s]\d{3})+|\d{4,6})\s*(?:€|EUR)", text)
        ez = re.search(r"(?:EZ|Erstzulassung)\s*:?\s*(\d{1,2}/\d{4}|\d{4})", text)
        km = re.search(r"(\d{1,3}(?:[.\s]\d{3})+|\d{1,6})\s*km\b", text)
        ps = re.search(r"\((\d{2,3})\s*PS\)|(\d{2,3})\s*PS\b", text)
        ort = re.search(r"\b(?:DE-)?(\d{5})\s+([A-ZÄÖÜ][\wäöüß .\-/]+)", text)
        alt = autos.get(nr, {})
        autos[nr] = {
            "id": nr, "datum": datum,
            "titel": titel or alt.get("titel", ""),
            "preis": int(re.sub(r"\D", "", preis.group(1))) if preis else alt.get("preis"),
            "ez": ez.group(1) if ez else alt.get("ez", ""),
            "km": int(re.sub(r"\D", "", km.group(1))) if km else alt.get("km"),
            "ps": int(ps.group(1) or ps.group(2)) if ps else alt.get("ps"),
            "plz": ort.group(1) if ort else alt.get("plz", ""),
            "ort": ort.group(2).strip()[:40] if ort else alt.get("ort", ""),
            "bild": bild.group(1) if bild else alt.get("bild", ""),
            "text": " · ".join(zeilen[:12])[:600],
            "unfall": bool(re.search(r"unfall|beschädigt|defekt", text, re.I)),
        }
    return list(autos.values())


def suchen(melde=print):
    from ..melden import _mail_zugang   # gleiche Zugangsdaten wie für die Benachrichtigung
    zugang = _mail_zugang()
    if not zugang:
        raise Uebersprungen("mobile.de braucht das Gmail-App-Passwort in mail_zugang.txt "
                            "und einen mobile.de-Suchauftrag (siehe ANLEITUNG.md)")
    try:
        imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=60)
        imap.login(zugang["von"], zugang["pw"])
        imap.select("INBOX", readonly=True)   # nur lesen – es wird nichts verändert oder gelöscht
        seit = (datetime.now() - timedelta(days=TAGE_ZURUECK)).strftime("%d-%b-%Y")
        status, daten = imap.search(None, f'(SINCE {seit} FROM "mobile.de")')
        nummern = daten[0].split() if status == "OK" else []
        mails = []
        for n in nummern:
            status, teile = imap.fetch(n, "(RFC822)")
            if status == "OK" and teile and isinstance(teile[0], tuple):
                mails.append(email.message_from_bytes(teile[0][1]))
        imap.logout()
    except (imaplib.IMAP4.error, OSError) as f:
        raise SeitenFehler(f"Gmail-Postfach nicht lesbar: {f}")

    autos = {}
    for nachricht in mails:
        betreff = "".join(t.decode(c or "utf-8", "replace") if isinstance(t, bytes) else t
                          for t, c in decode_header(nachricht.get("Subject", "")))
        try:
            datum = email.utils.parsedate_to_datetime(nachricht.get("Date")).isoformat(timespec="seconds")
        except (TypeError, ValueError):
            datum = ""
        for a in autos_aus_mail(_html_der_mail(nachricht), datum):
            if a["id"] not in autos or a["datum"] >= autos[a["id"]]["datum"]:
                a["betreff"] = betreff
                autos[a["id"]] = a
    melde(f"  {len(mails)} mobile.de-E-Mails der letzten {TAGE_ZURUECK} Tage gelesen, {len(autos)} Inserate darin")
    if mails and not autos:
        melde("  ACHTUNG: In den E-Mails wurden keine Inserate erkannt – bitte Bescheid geben (Format geändert?)")
        for nachricht in mails[:5]:
            betreff = "".join(x.decode(c or "utf-8", "replace") if isinstance(x, bytes) else x
                              for x, c in decode_header(nachricht.get("Subject", "")))
            melde("    Diagnose: " + _diagnose(betreff, _html_der_mail(nachricht)))
    funde = []
    for a in autos.values():
        fz = fahrzeug_bauen(
            quelle=KUERZEL, quell_id=a["id"], titel=a["titel"] or profile.F("voll"),
            link=f"https://suchen.mobile.de/fahrzeuge/details.html?id={a['id']}", land_code="DE",
            preis=a["preis"], waehrung="EUR", km=a["km"], ort=a["ort"], plz=a["plz"],
            erstzulassung=a["ez"], modell=profile.F("voll"),
            beschreibung=f"Aus mobile.de-Suchauftrag vom {a['datum'][:10]}: {a['text']}",
            fotos=[a["bild"]] if a["bild"] else [], ps=a["ps"],
            schaden="laut E-Mail Unfall/Schaden" if a["unfall"] else "")
        if fz:
            funde.append(fz)
    # Alles, was in keiner E-Mail der letzten 30 Tage mehr vorkommt, gilt danach als "nicht mehr online".
    return funde
