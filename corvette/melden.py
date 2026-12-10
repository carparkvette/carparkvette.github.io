"""Benachrichtigung bei neuen Autos (alle aktiven Suchen) und Preissenkungen.

Zwei Wege:
1. Windows-Meldung unten rechts (klappt immer, wenn der PC an ist und du angemeldet bist).
2. E-Mail über Gmail – nur, wenn in mail_zugang.txt ein App-Passwort eingetragen ist.
"""
import base64
import html
import json
import os
import smtplib
import subprocess
from email.mime.text import MIMEText
from pathlib import Path

from . import einstellungen as E
from .entfernung import luftlinie_km

# Diese "Absender-Kennung" gehört zur Windows PowerShell – so darf die Meldung erscheinen.
WINDOWS_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
HOECHSTENS_IN_MAIL = 40


def _zahl(x) -> str:
    return f"{round(x):,}".replace(",", ".") if x is not None else "?"


def _passt(z, entfernung) -> bool:
    if E.MELDEN_MAX_PREIS_EUR and z["preis_eur"] and z["preis_eur"] > E.MELDEN_MAX_PREIS_EUR:
        return False
    if E.MELDEN_MAX_ENTFERNUNG_KM and entfernung and entfernung > E.MELDEN_MAX_ENTFERNUNG_KM:
        return False
    if E.MELDEN_LAENDER and z["land"] not in E.MELDEN_LAENDER:
        return False
    return True


def merkliste() -> set:
    """Die Merkliste aus der Übersicht. Der Knopf "Merkliste für Meldungen speichern" legt sie
    als corvette_merkliste.json in den Download-Ordner – die neueste Datei zählt."""
    ordner = Path.home() / "Downloads"
    dateien = sorted(ordner.glob("corvette_merkliste*.json"), key=lambda p: p.stat().st_mtime)
    if not dateien:
        return set()
    try:
        return set(json.loads(dateien[-1].read_text(encoding="utf-8")).keys())
    except Exception:  # noqa: BLE001
        return set()


def _eintraege(db, neue: list, billiger: list, weg: list, merk: set) -> list[dict]:
    """Holt die Daten der gemeldeten Autos aus der Datenbank (mit Entfernung).
    Gemerkte Autos werden immer gemeldet – auch wenn sie nicht zu den Melde-Filtern passen."""
    liste = []
    arten = [(s, "neu", None) for s in neue]
    arten += [(s, "billiger", alt) for s, alt in billiger if E.MELDEN_PREISSENKUNGEN or s in merk]
    arten += [(s, "weg", None) for s in weg if s in merk]
    for schluessel, art, alter_preis in arten:
        z = db.execute("SELECT * FROM fahrzeuge WHERE schluessel=?", (schluessel,)).fetchone()
        if not z:
            continue
        entfernung = luftlinie_km(z["lat"], z["lon"]) if z["lat"] is not None else None
        gemerkt = schluessel in merk
        if not gemerkt and not _passt(z, entfernung):
            continue
        fotos = json.loads(z["fotos"] or "[]")
        lokal = z["foto_lokal"] if z["foto_lokal"] not in (None, "", "-") else ""
        liste.append({
            "art": art, "alter_preis": alter_preis, "gemerkt": gemerkt,
            "titel": z["titel"], "preis": z["preis_eur"], "jahr": z["baujahr"], "km": z["km"],
            "land": z["land"], "ort": z["standort"], "quelle": z["quelle"], "link": z["link"],
            "zustand": z["zustand"], "weg": entfernung, "profil": _profil_kurz(z["profil"]), "foto": fotos[0] if fotos else "",
            "foto_datei": (E.FOTO_ORDNER / lokal).as_uri() if lokal else "",
        })
    return liste


def _profil_kurz(pid) -> str:
    from .profile import PROFILE
    p = PROFILE.get(pid or "c5")
    return p.kurz if p else "C5"


def _kurz(e: dict) -> tuple[str, str]:
    """Überschrift und Text für eine Meldung."""
    stern = "⭐ " if e.get("gemerkt") else ""
    if e["art"] == "billiger":
        kopf = f"{stern}💶 Billiger: {_zahl(e['alter_preis'])} → {_zahl(e['preis'])} €"
    elif e["art"] == "weg":
        kopf = f"{stern}❌ Nicht mehr online (verkauft?): {e.get('profil', 'C5')} {e['jahr'] or ''} · {_zahl(e['preis'])} €"
    else:
        kopf = f"🆕 Corvette {e.get('profil', 'C5')} {e['jahr'] or ''} · {_zahl(e['preis'])} €"
    teile = [f"{_zahl(e['km'])} km" if e["km"] else "", e["land"],
             f"≈ {_zahl(e['weg'])} km entfernt" if e["weg"] is not None else "", e["quelle"]]
    return kopf, " · ".join(t for t in teile if t) + "\n" + (e["titel"] or "")[:90]


def _windows_meldung(kopf: str, text: str, bild: str = "", link: str = ""):
    ziel = html.escape(link or E.BERICHT_DATEI.as_uri(), quote=True)
    bild_xml = f'<image placement="hero" src="{html.escape(bild, quote=True)}"/>' if bild else ""
    xml = (f'<toast activationType="protocol" launch="{ziel}"><visual><binding template="ToastGeneric">'
           f"<text>{html.escape(kopf)}</text><text>{html.escape(text)}</text>{bild_xml}"
           f"</binding></visual></toast>")
    skript = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null;"
        "$x = New-Object Windows.Data.Xml.Dom.XmlDocument;"
        f"$x.LoadXml([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{base64.b64encode(xml.encode()).decode()}')));"
        f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{WINDOWS_APP_ID}')"
        ".Show((New-Object Windows.UI.Notifications.ToastNotification $x))")
    erg = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand",
                          base64.b64encode(skript.encode("utf-16-le")).decode()],
                         timeout=60, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if erg.returncode != 0 or b'S="Error"' in erg.stderr:
        raise RuntimeError(erg.stderr.decode("cp850", errors="replace").strip()[:300])


def _mail_zugang() -> dict | None:
    # In der Cloud (GitHub): Zugangsdaten aus dem gesperrten "Secrets"-Tresor, nie aus einer Datei
    if os.environ.get("GMAIL_ADRESSE") and os.environ.get("GMAIL_APP_PASSWORT"):
        return {"von": os.environ["GMAIL_ADRESSE"], "an": os.environ.get("MAIL_AN") or os.environ["GMAIL_ADRESSE"],
                "pw": os.environ["GMAIL_APP_PASSWORT"].replace(" ", "")}
    if not E.MAIL_ZUGANG_DATEI.exists():
        return None
    werte = {}
    for zeile in E.MAIL_ZUGANG_DATEI.read_text(encoding="utf-8-sig").splitlines():
        if "=" in zeile and not zeile.strip().startswith("#"):
            k, v = zeile.split("=", 1)
            werte[k.strip().lower()] = v.strip()
    pw = werte.get("app-passwort", "").replace(" ", "")
    if not pw or "..." in pw or not werte.get("gmail-adresse"):
        return None
    return {"von": werte["gmail-adresse"], "an": werte.get("an") or werte["gmail-adresse"], "pw": pw}


def _zusammenfassung(eintraege: list[dict]) -> str:
    neu_je = {}
    for e in eintraege:
        if e["art"] == "neu":
            neu_je[e.get("profil", "C5")] = neu_je.get(e.get("profil", "C5"), 0) + 1
    neu = ", ".join(f"{n} neue {p}" for p, n in neu_je.items())
    billiger = sum(e["art"] == "billiger" for e in eintraege)
    weg = sum(e["art"] == "weg" for e in eintraege)
    return " + ".join(x for x in (neu, f"{billiger} billiger" if billiger else "",
                                  f"{weg} gemerkte weg" if weg else "") if x)


def _mail_senden(zugang: dict, eintraege: list[dict]):
    betreff = _zusammenfassung(eintraege)
    zeilen = []
    for e in eintraege[:HOECHSTENS_IN_MAIL]:
        kopf, text = _kurz(e)
        bild = (f'<img src="{html.escape(e["foto"], quote=True)}" width="280" style="border-radius:8px;display:block">'
                if e["foto"].startswith("http") else "")
        zeilen.append(
            f'<tr><td style="padding:10px 0;border-bottom:1px solid #ddd">{bild}'
            f'<b style="font-size:16px">{html.escape(kopf)}</b><br>'
            f'{html.escape(text).replace(chr(10), "<br>")}<br>Zustand: {html.escape(e["zustand"] or "?")}<br>'
            f'<a href="{html.escape(e["link"], quote=True)}">➜ Inserat öffnen</a></td></tr>')
    rest = len(eintraege) - HOECHSTENS_IN_MAIL
    inhalt = (f'<div style="font-family:Arial,sans-serif;max-width:600px"><h2>🏎️ {html.escape(betreff)}</h2>'
              f'<table width="100%">{"".join(zeilen)}</table>'
              + (f"<p>… und {rest} weitere – siehe Übersicht auf dem PC.</p>" if rest > 0 else "")
              + "<p style='color:#888;font-size:12px'>Gesendet vom Corvette-Sucher auf deinem PC.</p></div>")
    nachricht = MIMEText(inhalt, "html", "utf-8")
    nachricht["Subject"] = "🏎️ " + betreff
    nachricht["From"] = zugang["von"]
    nachricht["To"] = zugang["an"]
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as server:
        server.login(zugang["von"], zugang["pw"])
        server.send_message(nachricht)


def melden(db, neue: list, billiger: list, weg: list | None = None):
    eintraege = _eintraege(db, neue, billiger, weg or [], merkliste())
    if not eintraege:
        return
    print(f"\nMelde {len(eintraege)} Auto(s) (neu oder billiger) ...")
    if E.MELDEN_WINDOWS:
        try:
            # Immer nur EINE Meldung pro Suchlauf (also höchstens eine alle 30 Minuten)
            if len(eintraege) == 1:
                e = eintraege[0]
                kopf, text = _kurz(e)
                _windows_meldung(kopf, text, e["foto_datei"], e["link"])
            else:
                kopf = "🏎️ " + _zusammenfassung(eintraege)
                symbol = {"neu": "🆕", "billiger": "💶", "weg": "❌"}
                zeilen = [f"{'⭐' if e['gemerkt'] else ''}{symbol[e['art']]} {e['jahr'] or ''} · {_zahl(e['preis'])} € · {e['land']}"
                          for e in eintraege[:4]]
                if len(eintraege) > 4:
                    zeilen.append(f"… und {len(eintraege) - 4} weitere")
                _windows_meldung(kopf, "\n".join(zeilen) + "\nKlicken öffnet die Übersicht.")
            print("  Windows-Meldung gezeigt")
        except Exception as f:  # noqa: BLE001
            print(f"  Windows-Meldung ging nicht: {f}")
    # In der Cloud keine E-Mails: Neues und Preissenkungen stehen auf der Webseite.
    # (Das Gmail-Passwort dort dient nur zum LESEN der mobile.de-Suchauftrags-Mails.)
    zugang = None if E.CLOUD else _mail_zugang()
    if zugang:
        try:
            _mail_senden(zugang, eintraege)
            print(f"  E-Mail an {zugang['an']} gesendet")
        except Exception as f:  # noqa: BLE001
            print(f"  E-Mail ging nicht: {f}")
    else:
        print("  (E-Mail aus: in mail_zugang.txt fehlt noch das App-Passwort)")
