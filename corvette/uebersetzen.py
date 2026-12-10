"""Übersetzt Inseratstexte (Polnisch, Englisch, Tschechisch, Japanisch …) ins Deutsche.

Benutzt "Argos Translate" – ein freies Übersetzungsprogramm, das komplett auf dem
eigenen Rechner (bzw. dem Cloud-Rechner) läuft. Es wird kein fremder Dienst gefragt.
Jeder Text wird nur einmal übersetzt und in der Datenbank gemerkt; ändert der
Verkäufer den Text, wird neu übersetzt.

Ist das Programm nicht installiert (z. B. auf dem PC), passiert einfach nichts.
"""
import hashlib
import json
import time

# langdetect-Kürzel -> Argos-Kürzel (Sprachen, die bei uns vorkommen)
SPRACHEN = {"en": "en", "pl": "pl", "cs": "cs", "sk": "sk", "fr": "fr", "nl": "nl", "sv": "sv",
            "no": "nb", "da": "da", "ja": "ja", "it": "it", "bg": "bg", "es": "es", "ro": "ro",
            "hu": "hu", "lv": "lv", "pt": "pt", "fi": "fi", "lt": "lt", "et": "et", "sl": "sl"}
NAMEN = {"en": "Englisch", "pl": "Polnisch", "cs": "Tschechisch", "sk": "Slowakisch", "fr": "Französisch",
         "nl": "Niederländisch", "sv": "Schwedisch", "nb": "Norwegisch", "da": "Dänisch", "ja": "Japanisch",
         "it": "Italienisch", "bg": "Bulgarisch", "es": "Spanisch", "ro": "Rumänisch", "hu": "Ungarisch",
         "lv": "Lettisch", "pt": "Portugiesisch", "fi": "Finnisch", "lt": "Litauisch", "et": "Estnisch",
         "sl": "Slowenisch"}
MAX_ZEICHEN = 3000


def _tabelle(db):
    db.execute("""CREATE TABLE IF NOT EXISTS uebersetzung (
        schluessel TEXT PRIMARY KEY, hash TEXT, sprache TEXT, text TEXT, liste TEXT)""")


def _hash(text, liste):
    return hashlib.sha1((text + "\n" + "\n".join(liste)).encode("utf-8")).hexdigest()[:16]


def anzeige_texte(db) -> dict:
    """Die Texte, die auf der Seite stehen (wie in bericht.py): schluessel -> (text, liste)."""
    from . import inserat_text
    texte = inserat_text.alle(db)
    erg = {}
    for k, beschreibung in db.execute("SELECT schluessel, beschreibung FROM fahrzeuge WHERE online=1"):
        volltext, liste = texte.get(k, ("", []))
        erg[k] = (volltext if len(volltext) > len(beschreibung or "") else (beschreibung or ""), liste)
    return erg


def passend(eintrag, text, liste):
    """Übersetzung nur benutzen, wenn sie zum aktuellen Text gehört."""
    return eintrag and eintrag[3] == _hash((text or "")[:MAX_ZEICHEN], list(liste or [])[:80])


def alle(db) -> dict:
    """schluessel -> (sprache, deutscher Text, deutsche Ausstattungsliste, hash)"""
    _tabelle(db)
    return {z[0]: (z[2], z[3] or "", json.loads(z[4] or "[]"), z[1])
            for z in db.execute("SELECT schluessel, hash, sprache, text, liste FROM uebersetzung")}


def ergaenzen(db, texte: dict, max_sekunden: int, melde=print):
    """texte: schluessel -> (text, ausstattungsliste) der Autos, die gerade online sind."""
    try:
        from langdetect import DetectorFactory, detect
        import argostranslate.package as paket
        import argostranslate.translate as argos
    except ImportError:
        return  # Übersetzer nicht installiert – nichts tun
    DetectorFactory.seed = 0
    _tabelle(db)
    fertig = {k: h for k, h in db.execute("SELECT schluessel, hash FROM uebersetzung")}
    offen = []
    for k, (text, liste) in texte.items():
        text, liste = (text or "")[:MAX_ZEICHEN], list(liste or [])[:80]
        if (len(text) < 25 and not liste) or fertig.get(k) == _hash(text, liste):
            continue
        try:
            sprache = detect((text or " ".join(liste))[:800])
        except Exception:
            sprache = "?"
        offen.append((k, text, liste, sprache))
    if not offen:
        return
    # zuerst die "schweren" Sprachen (Polnisch, Tschechisch …), Englisch zum Schluss
    offen.sort(key=lambda x: (x[3] == "en", len(x[1])))
    melde(f"\nÜbersetzen: {len(offen)} Texte offen …")
    beginn, n, geladen, fehlt = time.time(), 0, set(), set()
    for k, text, liste, sprache in offen:
        if time.time() - beginn > max_sekunden:
            break
        h = _hash(text, liste)
        quelle = SPRACHEN.get(sprache)
        if quelle and quelle not in geladen and quelle not in fehlt:
            try:
                if _modelle(paket, quelle):
                    geladen.add(quelle)
                else:
                    fehlt.add(quelle)
            except Exception as fehler:
                melde(f"  Sprachmodell {quelle} nicht ladbar: {fehler}")
                fehlt.add(quelle)
        if sprache == "de" or not quelle or quelle in fehlt:
            # schon Deutsch oder Sprache nicht übersetzbar -> merken, nicht nochmal prüfen
            db.execute("INSERT OR REPLACE INTO uebersetzung VALUES (?,?,?,?,?)", (k, h, sprache, "", "[]"))
            continue
        try:
            de_text = argos.translate(text, quelle, "de") if text else ""
            de_liste = []
            if liste:
                teile = argos.translate("\n".join(liste), quelle, "de").split("\n")
                de_liste = teile if len(teile) == len(liste) else []
        except Exception as fehler:
            melde(f"  Übersetzung {k} ({sprache}) fehlgeschlagen: {fehler}")
            continue
        db.execute("INSERT OR REPLACE INTO uebersetzung VALUES (?,?,?,?,?)",
                   (k, h, quelle, de_text, json.dumps(de_liste, ensure_ascii=False)))
        n += 1
        if n % 20 == 0:
            db.commit()
    db.commit()
    melde(f"  {n} Texte übersetzt ({round(time.time() - beginn)} s), noch offen: {len(offen) - n}")


def _modelle(paket, quelle):
    """Lädt die nötigen Sprachmodelle (einmalig, danach liegen sie im Zwischenspeicher)."""
    """True, wenn danach alles da ist."""
    noetig = [("en", "de")] + ([(quelle, "en")] if quelle != "en" else [])

    def da():
        return {(p.from_code, p.to_code) for p in paket.get_installed_packages()}
    if all(x in da() for x in noetig):
        return True
    if not getattr(_modelle, "index", False):
        paket.update_package_index()
        _modelle.index = True
    vorhanden = da()
    for p in paket.get_available_packages():
        if (p.from_code, p.to_code) in noetig and (p.from_code, p.to_code) not in vorhanden:
            paket.install_from_path(p.download())
    return all(x in da() for x in noetig)
