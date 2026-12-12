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


# Mehrere Webseiten gleichzeitig durchsuchen (jede Seite selbst bleibt nacheinander und mit Pause,
# siehe werkzeug.abrufen). Jede Seite geht ihre Fahrzeugfamilien nacheinander durch.
GLEICHZEITIG = int(os.environ.get("SUCH_STRAENGE", "12"))
_AUSGABE = threading.local()


class _StrangAusgabe:
    """print() eines Such-Strangs landet in dessen Puffer und erscheint später am Stück."""

    def __init__(self, echt):
        self.echt = echt

    def write(self, s):
        puffer = getattr(_AUSGABE, "puffer", None)
        if puffer is None:
            return self.echt.write(s)
        puffer.append(s)
        return len(s)

    def flush(self):
        if getattr(_AUSGABE, "puffer", None) is None:
            self.echt.flush()

    def __getattr__(self, name):
        return getattr(self.echt, name)


def _seite_alle_familien(seite, familien):
    """Läuft in einem eigenen Strang: diese Seite für jede Familie durchsuchen. Speichern macht der Haupt-Strang."""
    ergebnisse = []
    for familie, titel in familien:
        profile.FAMILIE = familie
        _AUSGABE.puffer = []
        start = datenbank.jetzt()
        try:
            funde, vollstaendig, fehler = _mit_suchwoertern(seite)
            art = "ok"
            if getattr(seite, "NUR_NEUE", False):
                vollstaendig = False   # liefert nur neue Inserate -> nichts als "nicht mehr online" markieren
        except Uebersprungen as grund:
            art, funde, vollstaendig, fehler = "übersprungen", [], False, str(grund)
        except Teilergebnis as teil:
            art, funde, vollstaendig, fehler = "teil", teil.funde, False, str(teil)
        except Exception as f:  # noqa: BLE001 – eine kaputte Seite soll die anderen nicht stoppen
            text = f if isinstance(f, SeitenFehler) else f"Programmfehler im Modul: {type(f).__name__}: {f}"
            art, funde, vollstaendig, fehler = "fehler", [], False, str(text)
        ergebnisse.append((familie, titel, art, funde, vollstaendig, fehler, start, "".join(_AUSGABE.puffer)))
        _AUSGABE.puffer = None
    profile.FAMILIE = None
    return ergebnisse


def alle_seiten_durchsuchen(db, nur=None):
    """Durchsucht die Seiten. Gibt (neue Autos, billigere Autos, verschwundene) für die Benachrichtigung zurück."""
    neue, billiger, weg = [], [], []
    db.execute("CREATE TABLE IF NOT EXISTS tagesabruf (quelle TEXT, familie TEXT, zeit REAL, PRIMARY KEY (quelle, familie))")
    auftraege = {}
    for familie in profile.familien():
        profile.FAMILIE = familie
        for seite in SEITEN:
            if nur and seite.KUERZEL not in nur:
                continue
            if seite.KUERZEL in profile.FAMILIEN[familie].get("ohne_seiten", ()):
                continue
            titel = f"\n=== {seite.NAME}{'' if familie == 'corvette' else ' · ' + profile.F('Modell')} ==="
            if getattr(seite, "EINMAL_AM_TAG", False):
                # Seiten mit Bot-Schutz: höchstens einmal in 20 Stunden je Fahrzeugfamilie fragen
                zuletzt = db.execute("SELECT zeit FROM tagesabruf WHERE quelle=? AND familie=?",
                                     (seite.KUERZEL, familie)).fetchone()
                if zuletzt and time.time() - zuletzt[0] < 20 * 3600:
                    continue
                db.execute("INSERT OR REPLACE INTO tagesabruf VALUES (?,?,?)", (seite.KUERZEL, familie, time.time()))
                db.commit()
            auftraege.setdefault(seite, []).append((familie, titel))
    profile.FAMILIE = None
    from concurrent.futures import ThreadPoolExecutor, as_completed
    echt = sys.stdout
    sys.stdout = _StrangAusgabe(echt)
    beginn = time.time()
    try:
        with ThreadPoolExecutor(max_workers=GLEICHZEITIG) as pool:
            laufend = [pool.submit(_seite_alle_familien, s, f) for s, f in auftraege.items()]
            seite_von = {z: s for z, s in zip(laufend, auftraege)}
            for z in as_completed(laufend):
                seite = seite_von[z]
                for familie, titel, art, funde, vollstaendig, fehler, start, text in z.result():
                    profile.FAMILIE = familie
                    print(titel)
                    if text:
                        print(text, end="" if text.endswith("\n") else "\n")
                    if art == "übersprungen":
                        print(f"  übersprungen: {fehler}")
                        continue
                    if art == "fehler":
                        print(f"  ACHTUNG: {fehler}")
                        print("  Diese Seite wird diesmal übersprungen; bisherige Daten bleiben unverändert.")
                        datenbank.suchlauf_merken(db, seite.KUERZEL, start, 0, False, fehler)
                        continue
                    if art == "teil":
                        print(f"  ACHTUNG: nur teilweise gelesen ({fehler}) – nichts wird als 'nicht mehr online' markiert")
                    ids = [p.id for p in profile.aktive()]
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
                sys.stdout.flush()
    finally:
        sys.stdout = echt
        profile.FAMILIE = None
    print(f"\nAlle Seiten durchsucht in {round((time.time() - beginn) / 60, 1)} Minuten ({GLEICHZEITIG} gleichzeitig).")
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
            t0 = time.time()
            try:
                f(*args)
            except Exception as fehler:  # noqa: BLE001
                db.rollback()
                print(f"\n  ACHTUNG: Schritt „{name}“ ging diesmal nicht: {type(fehler).__name__}: {fehler}")
            print(f"  [{name}: {round(time.time() - t0)} s]", flush=True)
        schritt("Wächter (Selbstprüfung)", waechter.pruefen, db)
        # KI schaut die Hauptfotos an (Karosserie, Transporter/LKW statt Auto) – nur wenn installiert
        schritt("KI-Bildprüfung", bildki.ergaenzen, db, 120 if "--schnell" in argumente else 2400)
        schritt("Koordinaten", entfernung.koordinaten_ergaenzen, db)
        schritt("VIN/Rückrufe", vin.ergaenzen, db)
        # Inseratstexte lesen (Ausstattung/Mängel/Reparaturen): kurz bei jedem Lauf, lange nachts
        schritt("Inseratstexte", inserat_text.ergaenzen, db, 180 if "--schnell" in argumente else 2700)
        # fremdsprachige Texte ins Deutsche übersetzen (nur wenn der Übersetzer installiert ist)
        # Übersetzen ist sehr langsam (ca. 20 s je Text) – darum nur im großen Nachtlauf, nicht halbstündlich
        if "--schnell" not in argumente:
            schritt("Übersetzen", lambda: uebersetzen.ergaenzen(db, uebersetzen.anzeige_texte(db), 2400))
        schritt("Meldungen", melden.melden, db, neue, billiger, weg)

    datei = bericht.erzeugen(db)
    print(f"\nFertig nach {round(time.time() - beginn)} Sekunden.")
    print(f"Übersicht: {datei}")
    if "--nicht-oeffnen" not in argumente:
        webbrowser.open(datei)


if __name__ == "__main__":
    main()
