"""Holt den vollen Beschreibungstext (und Ausstattungslisten) aus den Original-Inseraten.

Die Suchergebnisse der Seiten enthalten meist keinen Text. Darum wird jedes Inserat einmal
einzeln geöffnet – langsam (eine Seite nach der anderen pro Webseite, mit Pause) und nur
bei Seiten, die das erlauben. Gespeichert wird in der Tabelle "inserat_text".
"""
import html as html_lib
import json
import queue
import re
import threading
import time
from urllib.parse import urlparse

from .seiten.werkzeug import abrufen, flight_text

# Diese Seiten werden nicht geöffnet: kein Verkäufertext (Versicherungsauktionen), gesperrt,
# oder der Text kommt schon vollständig aus der Suche.
NICHT_HOLEN = {"mobilede_web", "iaai", "copart", "copart_ca", "gaspedaal", "mobilede", "mobilebg", "ebay"}
PAUSE_PRO_SEITE = 2.0   # Sekunden zwischen zwei Inseraten derselben Webseite
MAX_ZEICHEN = 6000

_WERBUNG = re.compile(r"^(finde jetzt|find your|köp |kup |koupit|bei autoscout|achetez)", re.I)


def _saeubern(text: str) -> str:
    text = html_lib.unescape(text or "")
    text = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>", "\n", text)
    text = re.sub(r"<li[^>]*>", "• ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html_lib.unescape(text).replace("\\n", "\n").replace("\\r", "")
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _json_texte(h: str, schluessel=("description",)) -> list[str]:
    """Alle JSON-Werte zu den Schlüsseln (auch in eingebetteten Daten)."""
    namen = "|".join(schluessel)
    aus = []
    for m in re.finditer(rf'\\?"(?:{namen})\\?"\s*:\s*\\?"((?:[^"\\]|\\.)*)', h):
        roh = m.group(1)
        try:
            wert = json.loads(f'"{roh}"')
            if "\\" in wert and '\\"' in roh:  # doppelt verpackt (Flight-Daten)
                wert = json.loads(f'"{wert}"')
        except ValueError:
            wert = roh
        aus.append(_saeubern(wert))
    return [t for t in aus if len(t) > 30 and not _WERBUNG.match(t)]


def _meta(h: str) -> str:
    m = re.search(r'<meta[^>]+(?:property|name)="(?:og:)?description"[^>]+content="([^"]*)"', h)
    return _saeubern(m.group(1)) if m else ""


def _zwischen(h: str, start: str, ende: str) -> str:
    m = re.search(start + r"(.*?)" + ende, h, re.S)
    return _saeubern(m.group(1)) if m else ""


def _laengster(*kandidaten) -> str:
    """Wählt die Beschreibung DIESES Inserats.

    Früher: der längste Text. Falsch – auf vielen Seiten (Kleinanzeigen, AutoScout24 …) stehen auch die
    Beschreibungen ähnlicher Anzeigen im Seitencode, und die waren oft länger. Jetzt:
    1. der erste Kandidat (gezielt aus dem Beschreibungsfeld der Seite gelesen), wenn er da ist;
    2. sonst der Text, der im Seitencode am häufigsten vorkommt (die eigene Beschreibung steht dort
       mehrfach, fremde Anzeigen nur einmal); bei Gleichstand der erste."""
    if kandidaten and kandidaten[0] and len(kandidaten[0]) > 30:
        return kandidaten[0]
    return _haeufigster(*kandidaten[1:]) or next((t for t in kandidaten if t), "")


def _haeufigster(*kandidaten) -> str:
    """Der Text, der im Seitencode am häufigsten vorkommt (= die eigene Beschreibung); bei Gleichstand der erste."""
    texte = [t for t in kandidaten if t and len(t) > 30]
    if not texte:
        return next((t for t in kandidaten if t), "")
    zaehler = {}
    for t in texte:
        zaehler[t[:200]] = zaehler.get(t[:200], 0) + 1
    beste = max(zaehler.values())
    return next(t for t in texte if zaehler[t[:200]] == beste)


def _liste(h: str, muster: str) -> list[str]:
    return list(dict.fromkeys(_saeubern(x) for x in re.findall(muster, h, re.S) if _saeubern(x)))


def text_aus_seite(quelle: str, h: str) -> tuple[str, list[str]]:
    """(Beschreibung, Ausstattungsliste) aus dem HTML eines Inserats."""
    ausst: list[str] = []
    if quelle == "uscartrader":
        text = _zwischen(h, r"Händlerbeschreibung", r'<div class="[^"]*translateAction|Ihr Preis mit Import')
    elif quelle == "bringatrailer":
        text = _zwischen(h, r'<div class="post-excerpt"[^>]*>', r'<div class="(?:listing-|essentials|post-)')
        teil = re.search(r"Listing Details</strong>\s*<ul>(.*?)</ul>", h, re.S) or \
            re.search(r"(?:Angebotsdetails|Details zum Angebot)</strong>\s*<ul>(.*?)</ul>", h, re.S)
        if teil:
            ausst = _liste(teil.group(1), r"<li[^>]*>(.*?)</li>")
        if len(text) < 200:
            text = _laengster(text, *_json_texte(h))
    elif quelle in ("bazos_cz", "bazos_sk"):
        text = _zwischen(h, r'<div class=["\']?popisdetail["\']?>', r"</div>")
    elif quelle == "bytbil":
        text = _zwischen(h, r'Beskrivning och övrig information</div>.*?pre-line;">', r"</div>")
        og = re.search(r'og:description" content="([^"]*)"', h)
        if og:
            teile = [t.strip() for t in _saeubern(og.group(1)).split(",")]
            ausst = [t for t in teile[4:] if t and not re.search(r"\d{4}|kr$|mil$", t)]
    elif quelle == "kleinanzeigen":
        text = _laengster(_zwischen(h, r'id="viewad-description-text"[^>]*>', r"</p>"), *_json_texte(h))
        ausst = _liste(h, r'<li class="checktag">(.*?)</li>')
    elif quelle in ("otomoto", "autovit"):
        text = _haeufigster(*_json_texte(h))
        m = re.search(r'"equipment"\s*:\s*\[(.*?)\]\s*\}\s*\]', h, re.S)
        if m:
            ausst = [_saeubern(x) for x in re.findall(r'"label"\s*:\s*"([^"]+)"', m.group(1))][1:]
    elif quelle == "autobazar":
        text = _haeufigster(*_json_texte(h, ("description", "text")))
        ausst = _liste(h, r'<li[^>]*class="[^"]*equipment[^"]*"[^>]*>(.*?)</li>')
    elif quelle in ("blocket", "finn", "dba"):
        text = _laengster(_zwischen(h, r'whitespace-pre-wrap[^"]*import-decoration">', r"</div>"), *_json_texte(h), _meta(h))
    elif quelle in ("marktplaats", "2dehands"):
        text = _laengster(_zwischen(h, r'data-collapsable="description">', r"</div>"), *_json_texte(h))
        ausst = _liste(h, r'<li[^>]*class="[^"]*CarAttributesAccordion[^"]*"[^>]*>(.*?)</li>')
    elif quelle == "willhaben":
        text = _zwischen(h, r'data-testid="ad-description-[^"]*"[^>]*>', r"</div>") or _haeufigster(*_json_texte(h))
        m = re.search(r'\{"name":"[A-Z_/]+","values":\[([^\]]*)\]\},\{"name":"DESCRIPTION"', h)
        if m:
            ausst = [x for x in re.findall(r'"([^"]+)"', m.group(1))]
    else:  # autoscout24, willhaben, marktplaats, 2dehands, finn, sauto, classiccars, dba, …
        text = _haeufigster(*_json_texte(h))
        if len(text) < 60 and quelle not in ("autoscout24",):
            text = _laengster(text, _meta(h))
    if quelle == "autoscout24":
        try:
            # neues Format (seit 2026): alles im Block __NEXT_DATA__ -> listingDetails
            from .seiten.werkzeug import json_aus_skript
            ld = json_aus_skript(h)["props"]["pageProps"]["listingDetails"]
            fz = ld.get("vehicle") or {}
            besch = _saeubern(ld.get("description") or "")
            text = _laengster(text, besch)
            ausst = [x.get("id") for liste in (fz.get("equipment") or {}).values() if isinstance(liste, list)
                     for x in liste if isinstance(x, dict) and isinstance(x.get("id"), str)]
            farbe = fz.get("bodyColorOriginal") or fz.get("bodyColor")
            if farbe:
                text = f"Außenfarbe: {farbe}{' (' + fz['bodyColor'] + ')' if fz.get('bodyColor') and fz['bodyColor'] != farbe else ''}\n{text}"
        except Exception:  # noqa: BLE001
            try:
                daten = flight_text(h) or h
                ausst = list(dict.fromkeys(re.findall(r'"as24":\[[^\]]*?"name":"([^"]+)"', daten)))
            except Exception:  # noqa: BLE001
                pass
    return text[:MAX_ZEICHEN], ausst[:120]


MEILE = 1.609344


def _zahl(s: str) -> int | None:
    ziffern = re.sub(r"[^\d]", "", s or "")
    return int(ziffern) if ziffern and len(ziffern) <= 7 else None


def km_aus_seite(h: str) -> int | None:
    """Kilometerstand aus den Daten der Inseratsseite (in km). None = steht nicht drin."""
    # schema.org: "mileageFromOdometer": {"value": 90198, "unitCode": "SMI"}
    m = re.search(r'"mileageFromOdometer"\s*:\s*\{([^}]{0,300})\}', h)
    if m:
        wert = re.search(r'"value"\s*:\s*"?([\d.,\s]+)', m.group(1))
        einheit = re.search(r'"unit(?:Code|Text)"\s*:\s*"([^"]*)"', m.group(1))
        zahl = _zahl(wert.group(1)) if wert else None
        if zahl is not None:
            meilen = not einheit or re.search(r"smi|mi", einheit.group(1), re.I)
            if einheit and re.search(r"km|kmt|kilo", einheit.group(1), re.I):
                meilen = False
            return round(zahl * MEILE) if meilen else zahl
    # ClassicCars: <span>Odometer:</span><span ...>90198</span> (Meilen)
    m = re.search(r"Odometer:\s*</span>\s*<span[^>]*>\s*([\d,.]+)", h)
    if m and _zahl(m.group(1)) is not None:
        return round(_zahl(m.group(1)) * MEILE)
    return None


_KM_TEXT = [
    # "MILEAGE: 90,198 mi", "Odometer reads 45,000", "45,123 miles", "45k miles"
    (re.compile(r"(?i)\b(?:mileage|odometer|miles)\W{0,4}(?:reads\W+|shows\W+|is\W+)?(\d{1,3}(?:[,.]\d{3})+|\d{2,6})\s*(k\b)?\s*(mi|miles|km)?"), None),
    (re.compile(r"(?i)\b(\d{1,3}(?:[,.]\d{3})+|\d{2,6})\s*(k)?\s*(?:original\s+|actual\s+)?(miles|mi\b)"), "mi"),
    # "Kilometerstand: 45.000", "Laufleistung 45 000 km", "najeto 45 000 km", "Tachostand"
    (re.compile(r"(?i)(?:kilometerstand|km[- ]?stand|laufleistung|tachostand|najeto|nájezd|najazd|najazdené|najeté|kilometrů|"
                r"kilometráž|stav tachometru|przebieg|mätarställning|miltal|kilometer|km-óra|futott|rulaj|пробег|走行距離|"
                r"kilometrage|kilométrage|chilometraggio|kilometraje)\W{0,6}(\d{1,3}(?:[.,\s]\d{3})+|\d{2,6})\s*(k\b|tis\.?|tkm)?\s*(km|miles|mil\b|mi\b)?"), "km"),
    # "nájezd 99xxx km", "120.xxx km" (Rest absichtlich verdeckt) -> ungefähr
    (re.compile(r"(?i)\b(\d{1,3})[.,]?(x{3})\s*(km|mi|miles)\b"), "km"),
]


def km_aus_text(text: str) -> int | None:
    """Kilometerstand aus freiem Text (in km). Nur plausible Werte (100 km … 600.000 km)."""
    for muster, standard in _KM_TEXT:
        for m in muster.finditer(text or ""):
            zahl = _zahl(m.group(1))
            if zahl is None:
                continue
            if m.group(2):          # "45k miles", "99xxx km", "120 tis. km"
                zahl *= 1000
            einheit = (m.group(3) or standard or "mi").lower()
            if einheit == "mil":     # schwedische Meile = 10 km
                km = zahl * 10
            elif einheit.startswith("mi"):
                km = round(zahl * MEILE)
            else:
                km = zahl
            if standard == "mi" and zahl < 1000 and not m.group(2) and \
                    not re.search(r"(?i)\b(?:only|just|actual|original|total|nur)\W+$", text[max(0, m.start() - 12):m.start()]) and \
                    not re.search(r"(?i)^\s*(?:actual|original|total)\b", text[m.end(1):m.end(1) + 12]) and \
                    not re.search(r"(?i)(?:actual|original)\s+miles", m.group(0)):
                continue  # "300 miles" ist eher eine Fahrstrecke als ein Tachostand
            if 100 <= km <= 600_000:
                return km
    return None


_JAHR_TEXT = re.compile(r"(?i)(?:baujahr|bj\.?|modelljahr|rok výroby|rok vyroby|r\.\s?v\.|rv\.?|rok produkcji|rocznik|bouwjaar|"
                        r"årsmodell|årsmodel|modellår|model year|year|année|anno|año|година|godina proizvodnje|an fabricatie|"
                        r"évjárat|gyártási év|vuosimalli|年式)\W{0,6}((?:19|20)\d\d)\b")


def jahr_aus_text(text: str, von: int, bis: int) -> int | None:
    """Baujahr aus freiem Text – nur wenn es zum gesuchten Modell passt (von…bis)."""
    for m in _JAHR_TEXT.finditer(text or ""):
        j = int(m.group(1))
        if von <= j <= bis:
            return j
    return None


def _tabelle(db):
    db.execute("""CREATE TABLE IF NOT EXISTS inserat_text (
        schluessel TEXT PRIMARY KEY, text TEXT, ausstattung TEXT, geholt_am TEXT, ok INTEGER)""")
    spalten = {z[1] for z in db.execute("PRAGMA table_info(inserat_text)")}
    if "km" not in spalten:
        # km: Kilometerstand von der Inseratsseite; -1 = nachgeschaut, steht nicht drin; NULL = noch nicht geschaut
        db.execute("ALTER TABLE inserat_text ADD COLUMN km INTEGER")


def km_alle(db) -> dict:
    """Kilometerstände, die nur auf der Inseratsseite oder im Text standen (schluessel -> km)."""
    _tabelle(db)
    erg = {}
    for z in db.execute("SELECT schluessel, km, text FROM inserat_text WHERE ok=1"):
        km = z["km"] if z["km"] and z["km"] > 0 else km_aus_text(z["text"])
        if km:
            erg[z["schluessel"]] = km
    return erg


TEXT_VERSION = 3   # 2 = eigene Beschreibung statt längstem Text der Seite; 3 = AutoScout24 neues Seitenformat (12/2026)


def _alte_verwerfen(db):
    db.execute("CREATE TABLE IF NOT EXISTS text_version (v INTEGER)")
    v = db.execute("SELECT max(v) FROM text_version").fetchone()[0] or 0
    if v < 2:
        # bis 12/2026 konnte bei vielen Seiten der Text einer ÄHNLICHEN Anzeige gespeichert sein -> neu lesen
        db.execute("DELETE FROM inserat_text WHERE schluessel IN (SELECT schluessel FROM fahrzeuge WHERE quelle NOT IN "
                   "('uscartrader', 'bazos_cz', 'bazos_sk', 'bytbil'))")
        db.execute("INSERT INTO text_version VALUES (?)", (TEXT_VERSION,))
        db.commit()
    elif v < 3:
        # AutoScout24 hatte das Seitenformat geändert: Beschreibung, Ausstattung und Farbe fehlten -> neu lesen
        db.execute("DELETE FROM inserat_text WHERE schluessel IN (SELECT schluessel FROM fahrzeuge WHERE quelle='autoscout24')")
        db.execute("INSERT INTO text_version VALUES (?)", (TEXT_VERSION,))
        db.commit()


def _norm(s: str) -> str:
    return re.sub(r"[^0-9a-zäöüßà-ÿ]+", "", (s or "").lower())


# Seiten, deren Kurztext in der Trefferliste sicher der Anfang der eigenen Beschreibung ist
KURZTEXT_IST_ANFANG = {"kleinanzeigen", "marktplaats", "2dehands", "kijiji", "bazos_cz", "bazos_sk"}


def passt_zu(volltext: str, kurztext: str, quelle: str = "kleinanzeigen") -> bool:
    """Prüft, ob der gelesene Volltext zur Kurzbeschreibung aus der Trefferliste passt.
    Die Kurzbeschreibung ist sicher die eigene; steht ihr Anfang nirgends im Volltext, ist es ein fremder Text."""
    if quelle not in KURZTEXT_IST_ANFANG:
        return True
    k, v = _norm(_saeubern(kurztext)), _norm(_saeubern(volltext))
    if len(k) < 50 or len(v) < 50:
        return True   # zu wenig zum Vergleichen
    stuecke = [k[i:i + 25] for i in range(0, min(len(k), 200) - 25, 25)]
    return any(s in v for s in stuecke)


def alle(db) -> dict:
    _tabelle(db)
    _alte_verwerfen(db)
    return {z["schluessel"]: (z["text"] or "", json.loads(z["ausstattung"] or "[]"))
            for z in db.execute("SELECT * FROM inserat_text WHERE ok=1")}


def ergaenzen(db, max_sekunden: int = 180, melde=print):
    """Holt die Texte für Autos, die noch keinen haben – höchstens max_sekunden lang."""
    _tabelle(db)
    _alte_verwerfen(db)
    offen = db.execute(
        "SELECT f.schluessel, f.quelle, f.link FROM fahrzeuge f LEFT JOIN inserat_text t USING (schluessel) "
        "WHERE f.online=1 AND (t.schluessel IS NULL OR (f.km IS NULL AND t.km IS NULL)) "
        "ORDER BY (f.profil != 'c7z06'), (f.land IN ('USA','Kanada')), f.gefunden_am DESC"
    ).fetchall()
    offen = [z for z in offen if z["quelle"] not in NICHT_HOLEN and z["link"]]
    if not offen:
        return
    # pro Webseite eine eigene Warteschlange – so wird keine Seite mit Anfragen überhäuft
    nach_seite: dict[str, list] = {}
    for z in offen:
        nach_seite.setdefault(urlparse(z["link"]).netloc, []).append(z)
    melde(f"\nLese Inseratstexte (Ausstattung, Mängel, Reparaturen): {len(offen)} offen, "
          f"höchstens {max_sekunden // 60} Min ...")
    ende = time.time() + max_sekunden
    ergebnisse: queue.Queue = queue.Queue()

    def arbeiter(liste):
        for z in liste:
            if time.time() > ende:
                return
            try:
                h = abrufen(z["link"], versuche=1, zeitlimit=25, pause=0)
                text, ausst = text_aus_seite(z["quelle"], h)
                ergebnisse.put((z["schluessel"], text, ausst, 1, km_aus_seite(h) or -1))
            except Exception:  # noqa: BLE001
                ergebnisse.put((z["schluessel"], "", [], 0, None))
            time.sleep(PAUSE_PRO_SEITE)

    faeden = [threading.Thread(target=arbeiter, args=(l,), daemon=True) for l in nach_seite.values()]
    for f in faeden:
        f.start()
    for f in faeden:
        f.join(timeout=max(1, ende - time.time() + 30))
    jetzt = time.strftime("%Y-%m-%dT%H:%M:%S")
    n = mit_text = 0
    while not ergebnisse.empty():
        schluessel, text, ausst, ok, km = ergebnisse.get()
        if not ok:
            continue  # beim nächsten Lauf nochmal versuchen
        db.execute("INSERT OR REPLACE INTO inserat_text (schluessel, text, ausstattung, geholt_am, ok, km) "
                   "VALUES (?,?,?,?,1,?)", (schluessel, text, json.dumps(ausst, ensure_ascii=False), jetzt, km))
        n += 1
        mit_text += bool(text or ausst)
    db.commit()
    melde(f"  {n} Inserate gelesen, {mit_text} davon mit Beschreibung/Ausstattung, "
          f"{len(offen) - n} kommen beim nächsten Lauf dran")
