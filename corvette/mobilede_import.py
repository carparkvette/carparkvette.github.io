"""mobile.de-Import aus der eigenen Browser-Sitzung des Nutzers.

Warum so: mobile.de verbietet Programmen in robots.txt die Suchseiten (Disallow: /fahrzeuge/search.html)
und blockt automatische Abrufe (HTTP 403, Bot-Schutz). Die offizielle Search-API braucht ein API-Account.
Erlaubt bleibt: Der Nutzer schaut sich mobile.de selbst im Browser an und tippt auf das Lesezeichen
„📥 Zu Carpark“. Das Lesezeichen liest NUR die gerade angezeigte Seite und legt damit auf GitHub
einen Eintrag (Issue) „mobile.de-Import“ an – angemeldet als der Nutzer selbst.

Ablauf hier (bei jedem Cloud-Lauf):
  1. offene Issues „mobile.de-Import“ des Repo-Besitzers holen (gh api)
  2. jeden Block (### <Anzeigen-ID> / Bild / Text) in ein Fahrzeug umwandeln – alle Fahrzeugfamilien probieren
  3. speichern (Quelle "mobilede", vollständig=False -> nichts anderes wird als offline markiert)
  4. Issue mit kurzer Antwort schließen
  5. importierte Autos, die 21 Tage nicht erneut importiert wurden, gelten als offline

Fehlerbehandlung: Netzwerk-/GitHub-Fehler -> nächster Lauf versucht es wieder (Issue bleibt offen).
"""
import json
import os
import re
import subprocess
from datetime import datetime, timedelta

from . import datenbank, profile
from .seiten.baukasten import fahrzeug_bauen

TITEL = "mobile.de-Import"
QUELLE = "mobilede_web"   # eigene Quelle, damit der E-Mail-Weg ("mobilede") sie nicht als offline markiert
ABLAUF_TAGE = 21


def _gh(*args, eingabe=None) -> str:
    r = subprocess.run(["gh", *args], capture_output=True, text=True, input=eingabe, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:300])
    return r.stdout


def _zahl(s):
    s = re.sub(r"[^\d]", "", s or "")
    return int(s) if s else None


def bloecke(text: str) -> list[dict]:
    """Zerlegt den Issue-Text in Anzeigen: [{"id", "bild", "text"}]."""
    ergebnis = []
    for teil in re.split(r"(?m)^###\s+", text or "")[1:]:
        zeilen = teil.strip().split("\n")
        m = re.match(r"(\d{5,})", zeilen[0].strip())
        if not m:
            continue
        bild = zeilen[1].strip() if len(zeilen) > 1 and zeilen[1].strip().startswith("http") else ""
        rest = " ".join(z.strip() for z in zeilen[(2 if bild else 1):])
        ergebnis.append({"id": m.group(1), "bild": bild, "text": re.sub(r"\s+", " ", rest).strip()})
    return ergebnis


def auswerten(b: dict) -> dict:
    """Holt Preis, km, EZ, Leistung, Ort und Titel aus dem sichtbaren Text einer mobile.de-Karte/Anzeige."""
    t = b["text"]
    t = re.sub(r"(?i)\b(gesponsert|sponsored|top|neu|new|parken|merken|vergleichen)\b", " ", t)
    preis = None
    m = re.search(r"(\d{1,3}(?:[.\s]\d{3})+|\d{3,7})\s*€", t)
    if m:
        preis = _zahl(m.group(1))
    km = _zahl((re.search(r"(\d{1,3}(?:[.\s]\d{3})+|\d{1,6})\s*km\b", t) or [None, ""])[1]) if re.search(r"\d\s*km\b", t) else None
    ez = (re.search(r"(?:EZ|Erstzulassung)\s*:?\s*(\d{2}/\d{4})", t) or re.search(r"\b(\d{2}/(?:19|20)\d\d)\b", t) or [None, ""])[1]
    ps = None
    m = re.search(r"\((\d{2,4})\s*PS\)", t) or re.search(r"(\d{2,4})\s*PS\b", t)
    if m:
        ps = int(m.group(1))
    else:
        m = re.search(r"(\d{2,3})\s*kW", t)
        if m:
            ps = round(int(m.group(1)) * 1.36)
    ort = ""
    m = re.search(r"\b([A-Z]{2})-(\d{4,5})\s+([A-ZÄÖÜ][\wäöüß.\- ]{1,30}?)(?=\s{1,}|$|,|•)", t)
    land = "DE"
    if m:
        land, ort = m.group(1), f"{m.group(2)} {m.group(3).strip()}"
    # Titel: alles vor dem ersten Preis / EZ / km
    ende = min([x.start() for x in (re.search(r"\d[\d.\s]*\s*€", t), re.search(r"\bEZ\b|Erstzulassung", t),
                                    re.search(r"\d[\d.]*\s*km\b", t)) if x] or [len(t)])
    titel = t[:ende].strip(" •,-|")[:140] or t[:100]
    privat = bool(re.search(r"(?i)\bprivat", t))
    return {"titel": titel, "preis": preis, "km": km, "ez": ez, "ps": ps, "ort": ort, "land": land,
            "verkaeufer": "Privat" if privat else "Händler", "getriebe": "Automatik" if re.search(r"(?i)automatik", t) else
            "Schaltgetriebe" if re.search(r"(?i)schaltgetriebe", t) else ""}


def fahrzeug(b: dict):
    """Probiert alle Fahrzeugfamilien – die erste, die das Auto erkennt, gewinnt."""
    d = auswerten(b)
    alt = profile.FAMILIE
    try:
        for familie in profile.familien():
            profile.FAMILIE = familie
            fz = fahrzeug_bauen(
                quelle=QUELLE, quell_id=b["id"], titel=d["titel"],
                link=f"https://suchen.mobile.de/fahrzeuge/details.html?id={b['id']}", land_code=d["land"],
                preis=d["preis"], waehrung="EUR", km=d["km"], ort=d["ort"], erstzulassung=d["ez"],
                modell=d["titel"], beschreibung=b["text"][:1500], fotos=[b["bild"]] if b["bild"] else [],
                verkaeufer=d["verkaeufer"], ps=d["ps"], getriebe=d["getriebe"])
            if fz:
                return fz
    finally:
        profile.FAMILIE = alt
    return None


def aus_issues(db, melde=print) -> int:
    """Liest offene Import-Issues ein. Gibt die Zahl der gespeicherten Autos zurück."""
    if not os.environ.get("GH_TOKEN") and not os.environ.get("GITHUB_TOKEN"):
        return 0
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    besitzer = repo.split("/")[0] if repo else ""
    try:
        issues = json.loads(_gh("issue", "list", "--state", "open", "--search", f"{TITEL} in:title", "--limit", "50",
                                "--json", "number,title,body,author"))
    except Exception as f:  # noqa: BLE001 – Netzwerk/GitHub: nächster Lauf versucht es wieder
        melde(f"  mobile.de-Import: GitHub nicht erreichbar ({f}) – nächster Lauf versucht es erneut")
        return 0
    gesamt = 0
    for i in issues:
        if not i.get("title", "").startswith(TITEL):
            continue
        if besitzer and (i.get("author") or {}).get("login", "").lower() != besitzer.lower():
            _gh("issue", "close", str(i["number"]), "--comment", "Nur der Besitzer des Projekts kann importieren.")
            continue
        bl = bloecke(i.get("body") or "")
        funde, unbekannt = {}, 0
        for b in bl:
            fz = fahrzeug(b)
            if fz:
                funde[fz.schluessel] = fz
            else:
                unbekannt += 1
        if funde:
            ids = [p.id for p in profile.PROFILE.values()]
            datenbank.speichern(db, QUELLE, list(funde.values()), False, ids)
            db.commit()
        gesamt += len(funde)
        text = (f"✅ {len(funde)} Autos übernommen" + (f", {unbekannt} passten zu keinem Suchprofil" if unbekannt else "") +
                ". Sie erscheinen nach dem nächsten Seitenaufbau auf carparkvette.github.io.")
        if not bl:
            text = "⚠️ Keine Anzeigen im Text gefunden – bitte das Lesezeichen auf einer mobile.de-Ergebnis- oder Anzeigenseite antippen."
        try:
            _gh("issue", "close", str(i["number"]), "--comment", text)
        except Exception as f:  # noqa: BLE001
            melde(f"  mobile.de-Import: Issue {i['number']} konnte nicht geschlossen werden ({f})")
        melde(f"  mobile.de-Import #{i['number']}: {len(bl)} Anzeigen, {len(funde)} passend")
    _ablaufen(db)
    return gesamt


def _ablaufen(db):
    """Importierte Autos, die lange nicht mehr importiert wurden, als offline markieren."""
    grenze = (datetime.now() - timedelta(days=ABLAUF_TAGE)).isoformat(timespec="seconds")
    db.execute("UPDATE fahrzeuge SET online=0, offline_seit=? WHERE quelle=? AND online=1 AND zuletzt_gesehen < ?",
               (datetime.now().isoformat(timespec="seconds"), QUELLE, grenze))
    db.commit()
