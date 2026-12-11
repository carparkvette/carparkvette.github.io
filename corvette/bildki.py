"""KI-Bildprüfung: schaut das Hauptfoto jedes Inserats an.

Verwendet das frei verfügbare Bild-Text-Modell CLIP (läuft offline auf dem Cloud-Rechner, kostenlos).
Es vergleicht das Foto mit kurzen Beschreibungen ("eine Limousine", "ein Kombi", "ein Transporter" …).

- Karosserie: Limousine / Kombi (Avant, Touring) / Coupé / Cabrio / Sportback – damit stimmt der
  Karosserie-Filter auch, wenn im Inserat kein Wort dazu steht (sonst wurde "Limousine" geraten).
  Nur bei Audi und BMW (eine Corvette mit abgenommenem Targa-Dach sähe für die KI wie ein Cabrio aus).
- Falsches Fahrzeug: zeigt das Hauptfoto klar einen Transporter, LKW/Traktor oder ein Motorrad,
  wird das Inserat aussortiert.

Jedes Foto wird nur einmal geprüft; das Ergebnis steht in der Tabelle ki_bild.
"""
import io
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from . import profile
from .seiten.werkzeug import abrufen

MODELL = "openai/clip-vit-base-patch32"
BESCHREIBUNG = {
    "limousine": "a photo of a sedan car with a separate trunk",
    "kombi": "a photo of a station wagon estate car with a long roof and a rear hatch",
    "coupe": "a photo of a two-door coupe car",
    "cabrio": "a photo of a convertible car",
    "sportback": "a photo of a four-door fastback liftback car",
    "innen": "a photo of a car interior with dashboard, steering wheel or seats",
    "teil": "a photo of loose car parts, wheels, rims or an engine",
    "van": "a photo of a van, minibus or camper van",
    "lkw": "a photo of a truck, a tractor or a trailer",
    "motorrad": "a photo of a motorcycle",
    "text": "a screenshot, a document or a picture with text",
}
LABELS = list(BESCHREIBUNG)
# Lackfarbe vom Foto (nur genutzt, wenn Inserat/Titel keine Farbe nennen). Test 12/2026 an 400 Autos mit
# bekannter Farbe: ab 60 % Sicherheit wird bei ~60 % der Fotos eine Farbe genannt, davon ~89 % richtig.
FARB_TEXT = {"Schwarz": "black", "Weiß": "white", "Silber": "silver", "Grau": "grey", "Rot": "red", "Blau": "blue",
             "Gelb": "yellow", "Grün": "green", "Orange": "orange", "Braun": "brown", "Gold/Beige": "beige", "Lila": "purple"}
FARB_LABELS = list(FARB_TEXT)
FARB_MIN = 0.6
KAROSSEN = {"audis4": ("limousine", "kombi"), "audis6": ("limousine", "kombi"), "bmw5": ("limousine", "kombi"),
            "audis5": ("coupe", "cabrio", "sportback"),
            "corvette": ("coupe", "cabrio"), "mustang": ("coupe", "cabrio")}
FREMD = ("van", "lkw", "motorrad")
NAME = {"limousine": "Limousine", "kombi": "Kombi", "coupe": "Coupé", "cabrio": "Cabrio", "sportback": "Sportback"}

# Wörter, mit denen das Inserat die Karosserie selbst nennt (dann gilt der Text, nicht die KI)
TEXT_KAROSSE = re.compile(r"avant|kombi|combi|estate|wagon|touring|\bsw\b|break|karavan|universal|limousine|\blim\b|sedan|saloon|"
                          r"berline|sedán|berlina|sedaan|cabrio|convertible|kabrio|coup[eé]|sportback", re.I)


def _tabelle(db):
    db.execute("CREATE TABLE IF NOT EXISTS ki_bild (schluessel TEXT PRIMARY KEY, url TEXT, karosserie TEXT, "
               "sicherheit REAL, fremd TEXT, werte TEXT, geprueft TEXT)")
    spalten = {z[1] for z in db.execute("PRAGMA table_info(ki_bild)")}
    if "farbe" not in spalten:   # NULL = Farbe noch nicht geprüft -> Foto wird nochmal angeschaut
        db.execute("ALTER TABLE ki_bild ADD COLUMN farbe TEXT")
        db.execute("ALTER TABLE ki_bild ADD COLUMN farbe_s REAL")


def alle(db) -> dict:
    """{schluessel: (karosserie, sicherheit, fremd)} für alle geprüften Inserate."""
    _tabelle(db)
    return {s: (k, w, f) for s, k, w, f in db.execute("SELECT schluessel, karosserie, sicherheit, fremd FROM ki_bild")}


def farben(db) -> dict:
    """{schluessel: Lackfarbe vom Foto} – nur sichere Ergebnisse."""
    _tabelle(db)
    return {s: f for s, f in db.execute("SELECT schluessel, farbe FROM ki_bild WHERE farbe != '' AND farbe IS NOT NULL")}


def farbe_auswerten(logits_karosse: dict, logits_farbe: dict) -> tuple[str, float]:
    """Farbe nur, wenn das Foto das Auto von außen zeigt und die KI sich sicher genug ist."""
    werte = _softmax(logits_karosse)
    if sum(werte[k] for k in AUSSEN) < 0.4:
        return "", 0.0
    f = _softmax(logits_farbe)
    beste = max(f, key=f.get)
    return (beste, round(f[beste], 3)) if f[beste] >= FARB_MIN else ("", round(f[beste], 3))


def _bild(url: str):
    from PIL import Image
    try:
        daten = abrufen(url, als_text=False, pause=0, versuche=1, zeitlimit=20)
        b = Image.open(io.BytesIO(daten)).convert("RGB")
        b.thumbnail((448, 448))
        # zum Quadrat auffüllen statt zuschneiden – sonst schneidet die KI das Heck ab (Avant/Limousine!)
        seite = max(b.size)
        quadrat = Image.new("RGB", (seite, seite), (128, 128, 128))
        quadrat.paste(b, ((seite - b.width) // 2, (seite - b.height) // 2))
        return quadrat
    except Exception:  # noqa: BLE001 – kaputtes Foto: dieses Auto einfach überspringen
        return None


# Das kostenlose CLIP-Modell unterscheidet Limousine/Avant im Test nur zu ~75 % richtig (wie Raten) –
# darum stellt es die Karosserie (noch) nicht um. Transporter/LKW/Motorrad erkennt es dagegen zuverlässig.
KAROSSE_AUS_KI = False

AUSSEN = ("limousine", "kombi", "coupe", "cabrio", "sportback")


def _softmax(logits: dict) -> dict:
    import math
    m = max(logits.values())
    e = {k: math.exp(v - m) for k, v in logits.items()}
    s = sum(e.values())
    return {k: v / s for k, v in e.items()}


def auswerten(logits: dict, familie: str) -> tuple[str, float, str]:
    """Aus den KI-Werten je Beschreibung: (Karosserie, Sicherheit 0–1, fremd).
    Schritt 1: zeigt das Foto überhaupt ein Auto von außen? Schritt 2: welche der Karosserien,
    die es für dieses Modell gibt (Limousine/Kombi bzw. Coupé/Cabrio/Sportback)?"""
    werte = _softmax(logits)
    aussen = sum(werte[k] for k in AUSSEN)
    oben = max(werte, key=werte.get)
    fremd = oben if oben in FREMD and werte[oben] >= 0.6 and aussen < 0.25 else ""
    karossen = KAROSSEN.get(familie, ())
    if aussen < 0.4 or not karossen:   # Innenraum, Teile, Text … – keine Aussage zur Karosserie
        return "", 0.0, fremd
    wahl = _softmax({k: logits[k] for k in karossen})
    beste = max(wahl, key=wahl.get)
    return beste, round(wahl[beste], 3), fremd


def ergaenzen(db, max_sekunden: int = 900, melde=print):
    try:
        import torch
        from transformers import CLIPModel, CLIPProcessor
    except ImportError:
        melde("  KI-Bildprüfung: Bilderkennung ist nicht installiert – übersprungen")
        return
    _tabelle(db)
    bekannt = {s: u for s, u in db.execute("SELECT schluessel, url FROM ki_bild WHERE farbe IS NOT NULL")}
    offen = []
    for s, fotos, pid in db.execute("SELECT schluessel, fotos, profil FROM fahrzeuge WHERE online=1 ORDER BY gefunden_am DESC"):
        liste = json.loads(fotos or "[]")
        p = profile.PROFILE.get(pid or "c5")
        if liste and p and bekannt.get(s) != liste[0]:
            offen.append((s, liste[0], p.familie))
    if not offen:
        return
    beginn = time.time()
    melde(f"\nKI-Bildprüfung: {len(offen)} Hauptfotos offen ...")
    modell = CLIPModel.from_pretrained(MODELL).eval()
    prozessor = CLIPProcessor.from_pretrained(MODELL)
    texte = [BESCHREIBUNG[k] for k in LABELS] + [f"a photo of a {FARB_TEXT[k]} car" for k in FARB_LABELS]
    fertig, weg = 0, 0
    with ThreadPoolExecutor(8) as laden:
        for i in range(0, len(offen), 32):
            if time.time() - beginn > max_sekunden:
                melde(f"  Zeit um – Rest beim nächsten Lauf ({len(offen) - i} offen)")
                break
            stapel = offen[i:i + 32]
            bilder = list(laden.map(lambda x: _bild(x[1]), stapel))
            gute = [(x, b) for x, b in zip(stapel, bilder) if b is not None]
            jetzt = datetime.now().isoformat(timespec="seconds")
            if gute:
                with torch.no_grad():
                    eingabe = prozessor(text=texte, images=[b for _, b in gute], return_tensors="pt", padding=True)
                    wk = modell(**eingabe).logits_per_image.tolist()
                for (s, url, familie), w in zip([x for x, _ in gute], wk):
                    werte = dict(zip(LABELS, w))
                    karosse, sicher, fremd = auswerten(werte, familie)
                    lack, lack_s = farbe_auswerten(werte, dict(zip(FARB_LABELS, w[len(LABELS):])))
                    db.execute("INSERT OR REPLACE INTO ki_bild (schluessel, url, karosserie, sicherheit, fremd, werte, geprueft, farbe, farbe_s) "
                               "VALUES (?,?,?,?,?,?,?,?,?)",
                               (s, url, karosse, sicher, fremd, json.dumps({k: round(v, 2) for k, v in werte.items()}), jetzt, lack, lack_s))
                    if fremd:
                        db.execute("UPDATE fahrzeuge SET online=0, offline_seit=datetime('now') WHERE schluessel=?", (s,))
                        weg += 1
            fertig += len(stapel)
            db.commit()
    melde(f"  {fertig} Fotos geprüft, {weg} Inserate mit Transporter/LKW/Motorrad aussortiert ({round(time.time() - beginn)} s)")


def variante_anpassen(va: str, familie: str, text: str, ki) -> str:
    """Setzt die Karosserie in der Variante nach dem KI-Ergebnis – nur wenn das Inserat sie nicht selbst nennt."""
    if not KAROSSE_AUS_KI or not ki or not va or familie not in ("audis4", "audis5", "audis6", "bmw5"):
        return va
    karosse, sicher, _ = ki
    if not karosse or (sicher or 0) < 0.75 or TEXT_KAROSSE.search(text or ""):
        return va
    if familie == "audis5":
        neu = {"coupe": "Coupé", "cabrio": "Cabrio", "sportback": "Sportback"}[karosse]
        return re.sub(r"S5 (?:Coupé|Cabrio|Sportback)", f"S5 {neu}", va)
    kombi = "Touring" if familie == "bmw5" else "Avant"
    if karosse == "kombi":
        return re.sub(r"\bLimousine\b", kombi, va)
    return re.sub(rf"\b{kombi}\b", "Limousine", va)
