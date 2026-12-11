"""Corvette-C5-Sucher – Hauptprogramm.

Aufruf:
    python main.py                 alles: suchen, speichern, Fotos, HTML-Seite
    python main.py --nur-bericht   nur die HTML-Seite neu erzeugen (ohne Internet)
    python main.py --nicht-oeffnen HTML-Seite am Ende nicht automatisch öffnen
    python main.py --nur kleinanzeigen,willhaben   nur diese Seiten durchsuchen
                                   (Kürzel siehe corvette/seiten/__init__.py)
    python main.py --schnell       nur die schnellen Seiten (für den Lauf alle 30 Minuten)
"""
import hashlib
import json
import re
import os
import queue
import sys
import threading
import time
import webbrowser

from corvette import mobilede_import, bericht, datenbank, entfernung, melden, profile, vin, inserat_text, uebersetzen, bildki, waechter
from corvette.einstellungen import DATEN_ORDNER, FOTO_ORDNER, FOTOS_HERUNTERLADEN
from corvette.seiten import SCHNELL, SEITEN
from corvette.seiten.werkzeug import ps_aus_text, SeitenFehler, Teilergebnis, Uebersprungen, abrufen

BILD_ANFAENGE = (b"\xff\xd8", b"\x89PNG", b"RIFF", b"GIF8")


def alle_seiten_durchsuchen(db, nur=None):
    """Durchsucht die Seiten. Gibt (neue Autos, billigere Autos) für die Benachrichtigung zurück."""
    neue, billiger, weg = [], [], []
    try:
        for familie in profile.familien():
            profile.FAMILIE = familie
            n, b, w = _seiten_durchsuchen(db, nur)
            neue += n
            billiger += b
            weg += w
    finally:
        profile.FAMILIE = None
    return neue, billiger, weg


def _seiten_durchsuchen(db, nur=None):
    """Alle Seiten für die gerade eingestellte Fahrzeugfamilie (profile.FAMILIE)."""
    neue, billiger, weg = [], [], []
    ids = [p.id for p in profile.aktive()]
    for seite in SEITEN:
        if nur and seite.KUERZEL not in nur:
            continue
        if seite.KUERZEL in profile.FAMILIEN[profile.FAMILIE].get("ohne_seiten", ()):
            continue
        print(f"\n=== {seite.NAME}{'' if profile.FAMILIE == 'corvette' else ' · ' + profile.F('Modell')} ===")
        start = datenbank.jetzt()
        if getattr(seite, "EINMAL_AM_TAG", False):
            # Seiten mit Bot-Schutz: höchstens einmal in 20 Stunden je Fahrzeugfamilie fragen
            db.execute("CREATE TABLE IF NOT EXISTS tagesabruf (quelle TEXT, familie TEXT, zeit REAL, PRIMARY KEY (quelle, familie))")
            zuletzt = db.execute("SELECT zeit FROM tagesabruf WHERE quelle=? AND familie=?",
                                 (seite.KUERZEL, profile.FAMILIE)).fetchone()
            if zuletzt and time.time() - zuletzt[0] < 20 * 3600:
                print("  heute schon abgefragt (diese Seite nur einmal am Tag)")
                continue
            db.execute("INSERT OR REPLACE INTO tagesabruf VALUES (?,?,?)", (seite.KUERZEL, profile.FAMILIE, time.time()))
            db.commit()
        try:
            funde, vollstaendig, fehler = _mit_suchwoertern(seite)
        except Uebersprungen as grund:
            print(f"  übersprungen: {grund}")
            continue
        except Teilergebnis as teil:
            print(f"  ACHTUNG: nur teilweise gelesen ({teil}) – nichts wird als 'nicht mehr online' markiert")
            funde, vollstaendig, fehler = teil.funde, False, str(teil)
        except Exception as f:  # noqa: BLE001 – eine kaputte Seite soll die anderen nicht stoppen
            # Bei einem Fehler nichts als "nicht mehr online" markieren.
            text = f if isinstance(f, SeitenFehler) else f"Programmfehler im Modul: {type(f).__name__}: {f}"
            print(f"  ACHTUNG: {text}")
            print("  Diese Seite wird diesmal übersprungen; bisherige Daten bleiben unverändert.")
            datenbank.suchlauf_merken(db, seite.KUERZEL, start, 0, False, str(text))
            continue
        # Beim allerersten Durchsuchen einer Seite ist alles "neu" – das wird nicht gemeldet.
        schon_mal = db.execute("SELECT 1 FROM suchlaeufe WHERE quelle=? AND gefunden>0 LIMIT 1",
                               (seite.KUERZEL,)).fetchone()
        stat = datenbank.speichern(db, seite.KUERZEL, funde, vollstaendig, ids)
        if schon_mal:
            neue += stat["neue_liste"]
            billiger += stat["billiger_liste"]
            weg += stat["weg_liste"]
        datenbank.suchlauf_merken(db, seite.KUERZEL, start, len(funde), vollstaendig, fehler)
        print(f"  {len(funde)} Autos gefunden: {stat['neu']} neu, {stat['preis_geaendert']} mit "
              f"Preisänderung, {stat['verschwunden']} nicht mehr online, {stat['wieder_da']} wieder da")
    return neue, billiger, weg


def _mit_suchwoertern(seite):
    """Freitext-Seiten (FREITEXT = True) suchen bei BMW nacheinander "535i" und "540i";
    die Treffer werden zusammengelegt. Gibt (funde, vollständig, fehler) zurück."""
    woerter = profile.SUCHWOERTER(seite.KUERZEL) if getattr(seite, "FREITEXT", False) else [None]
    if len(woerter) == 1:
        try:
            return seite.suchen(print), True, ""
        finally:
            profile.SUCHWORT = None
    alle, vollstaendig, fehler = {}, True, ""
    try:
        for wort in woerter:
            profile.SUCHWORT = wort
            print(f"  Suchwort „{wort}“:")
            try:
                funde = seite.suchen(print)
            except Teilergebnis as teil:
                funde, vollstaendig, fehler = teil.funde, False, str(teil)
            for fz in funde:
                alle[fz.schluessel] = fz
    finally:
        profile.SUCHWORT = None
    return list(alle.values()), vollstaendig, fehler


# Eindeutige Ausschlussgründe: solche Einträge sind sicher falsch (nicht nur "kein Baujahr")
KLAR_FALSCH = ("andere Marke", "kein Audi", "Teile-Anzeige", "A6 ohne 4.0", "im Titel – eher", "kein S4 im Titel",
               "kein S5 im Titel", "kein S6 im Titel", "andere Generation/Motor", "RS6", "RS-Modell", "B9-Hinweis", "B8-Hinweis", "Diesel",
               "-Optik/Umbau", "kleinerem Motor", "kein echter Sportmotor", "VIN: andere Generation")


def _ps_pruefen(ps, text):
    """Gespeicherte PS: kamen sie früher aus dem Text (alte Erkennung las z. B. "159111 KM" als 111 PS),
    werden sie neu gelesen; kamen sie aus den Daten der Seite, gelten sie weiter."""
    if not ps:
        return None
    alt = re.search(r"(\d{2,3})\s*(?:PS|hp|HP|ch|CV|pk|KM|LE|hk)\b", text or "")
    if alt and int(alt.group(1)) == ps:
        return ps_aus_text(text)
    return ps


def nachpruefen(db):
    """Prüft alle gespeicherten Inserate mit der aktuellen Erkennung erneut und nimmt klar falsche heraus
    (nur bei eindeutigen Gründen wie andere Marke, Diesel, VIN einer anderen Generation, A4 mit S4-Optik)."""
    weg = 0
    for pid, p in profile.PROFILE.items():
        profile.FAMILIE = p.familie
        for schluessel, titel, text, vin, ps in db.execute(
                "SELECT schluessel, titel, beschreibung, vin, ps FROM fahrzeuge WHERE profil=? AND online=1", (pid,)).fetchall():
            ok, grund = p.einstufen(titel=titel or "", text=text or "", modell="", vin=vin or "", ps=_ps_pruefen(ps, f"{titel} {text}"))
            if not ok and any(g in grund for g in KLAR_FALSCH):
                db.execute("UPDATE fahrzeuge SET online=0, offline_seit=datetime('now') WHERE schluessel=?", (schluessel,))
                weg += 1
    profile.FAMILIE = None
    db.commit()
    print(f"\n  Nachprüfung: {weg} falsche Inserate aussortiert")


def _ein_foto_laden(zeile):
    """Lädt das Hauptfoto eines Autos. Gibt (schluessel, dateiname oder '-') zurück."""
    url = json.loads(zeile["fotos"])[0]
    name = hashlib.sha1(zeile["schluessel"].encode()).hexdigest()[:16] + ".jpg"
    try:
        daten = abrufen(url, als_text=False, pause=0, versuche=1, zeitlimit=30)
        if not daten.startswith(BILD_ANFAENGE):
            raise SeitenFehler("kein Bild")
        (FOTO_ORDNER / name).write_bytes(daten)
    except Exception:
        name = "-"  # nicht erneut versuchen; die Übersicht zeigt dann das Online-Foto
    return zeile["schluessel"], name


def fotos_herunterladen(db, nochmal: bool = False):
    offen = datenbank.ohne_lokales_foto(db, nochmal)
    if not offen:
        return
    FOTO_ORDNER.mkdir(parents=True, exist_ok=True)
    print(f"\nLade {len(offen)} Hauptfotos herunter (8 gleichzeitig; dauert nur beim ersten Mal länger) ...")
    # 8 Helfer laden gleichzeitig. Sie laufen "im Hintergrund" (daemon): Hängt einer an einem
    # kaputten Bildserver fest, hält er das Programm nicht auf.
    auftraege, ergebnisse = queue.Queue(), queue.Queue()
    for zeile in offen:
        auftraege.put(zeile)

    def helfer():
        while True:
            try:
                zeile = auftraege.get_nowait()
            except queue.Empty:
                return
            ergebnisse.put(_ein_foto_laden(zeile))

    for _ in range(8):
        threading.Thread(target=helfer, daemon=True).start()
    for nr in range(1, len(offen) + 1):
        try:
            schluessel, name = ergebnisse.get(timeout=120)
        except queue.Empty:
            print(f"  {len(offen) - nr + 1} Fotos hängen fest – übersprungen (nächster Lauf versucht es erneut)")
            break
        datenbank.foto_merken(db, schluessel, name)
        if nr % 25 == 0 or nr == len(offen):
            db.commit()
            print(f"  {nr} / {len(offen)}")
    db.commit()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    argumente = sys.argv[1:]
    beginn = time.time()
    # Nur ein Suchlauf gleichzeitig (z. B. wenn der 30-Minuten-Lauf in den täglichen Lauf fällt)
    DATEN_ORDNER.mkdir(parents=True, exist_ok=True)
    sperre = open(DATEN_ORDNER / "laeuft.sperre", "a+")
    try:
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(sperre.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(sperre.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("Ein anderer Suchlauf läuft gerade – dieser wird übersprungen.")
        return
    db = datenbank.oeffnen()

    nur = None
    if "--nur" in argumente:
        nur = set(argumente[argumente.index("--nur") + 1].split(","))
    if "--schnell" in argumente:
        nur = SCHNELL

    if "--nur-bericht" not in argumente:
        neue, billiger, weg = alle_seiten_durchsuchen(db, nur)
        if os.environ.get("CORVETTE_CLOUD"):
            # mobile.de-Autos, die der Nutzer per Lesezeichen aus seiner Browser-Sitzung geschickt hat
            print("\n=== mobile.de (Import per Lesezeichen) ===")
            print(f"  {mobilede_import.aus_issues(db)} Autos übernommen")
        if FOTOS_HERUNTERLADEN:
            # beim großen (nächtlichen) Lauf auch früher fehlgeschlagene Fotos nochmal versuchen
            fotos_herunterladen(db, nochmal="--schnell" not in argumente)
        # Nebenschritte: ein Fehler darin darf nie die ganze Suche (und die neue Übersicht) verhindern
        def schritt(name, f, *args):
            try:
                f(*args)
            except Exception as fehler:  # noqa: BLE001
                db.rollback()
                print(f"\n  ACHTUNG: Schritt „{name}“ ging diesmal nicht: {type(fehler).__name__}: {fehler}")
        schritt("Wächter (Selbstprüfung)", waechter.pruefen, db)
        # KI schaut die Hauptfotos an (Karosserie, Transporter/LKW statt Auto) – nur wenn installiert
        schritt("KI-Bildprüfung", bildki.ergaenzen, db, 300 if "--schnell" in argumente else 2400)
        schritt("Koordinaten", entfernung.koordinaten_ergaenzen, db)
        schritt("VIN/Rückrufe", vin.ergaenzen, db)
        # Inseratstexte lesen (Ausstattung/Mängel/Reparaturen): kurz bei jedem Lauf, lange nachts
        schritt("Inseratstexte", inserat_text.ergaenzen, db, 240 if "--schnell" in argumente else 2700)
        # fremdsprachige Texte ins Deutsche übersetzen (nur wenn der Übersetzer installiert ist)
        schritt("Übersetzen", lambda: uebersetzen.ergaenzen(db, uebersetzen.anzeige_texte(db), 300 if "--schnell" in argumente else 2400))
        schritt("Meldungen", melden.melden, db, neue, billiger, weg)

    datei = bericht.erzeugen(db)
    print(f"\nFertig nach {round(time.time() - beginn)} Sekunden.")
    print(f"Übersicht: {datei}")
    if "--nicht-oeffnen" not in argumente:
        webbrowser.open(datei)


if __name__ == "__main__":
    main()
