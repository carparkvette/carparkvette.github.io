"""Richtet den Corvette-C5-Sucher auf einem neuen PC ein (wird von einrichten.bat gestartet).

1. Fragt nach dem Wohnort (für die Entfernungsangabe).
2. Legt die Vorlagen für E-Mail- und eBay-Zugang an.
3. Richtet die automatische Suche ein (alle 30 Minuten + täglich um 3 Uhr).
4. Erzeugt die Übersicht und öffnet sie.
"""
import json
import re
import sqlite3
import subprocess
import sys
import urllib.parse
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER))


def frage(text: str) -> str:
    try:
        return input(text).strip()
    except EOFError:
        return ""


def wohnort_einstellen():
    from corvette.seiten.werkzeug import PROGRAMM_KENNUNG, abrufen
    while True:
        ort = frage("Deine Postleitzahl und dein Ort (z. B. 10115 Berlin): ")
        land = frage("Land (einfach Enter drücken = Deutschland): ") or "Deutschland"
        ort = re.sub(r'["\\]', "", ort)
        if not ort:
            continue
        print("  Suche den Ort auf der Karte ...")
        try:
            url = ("https://nominatim.openstreetmap.org/search?format=json&limit=1&q="
                   + urllib.parse.quote(f"{ort}, {land}"))
            treffer = json.loads(abrufen(url, kennung=PROGRAMM_KENNUNG, versuche=2, zeitlimit=30, pause=1))
        except Exception as f:  # noqa: BLE001
            print(f"  Keine Verbindung zum Kartendienst ({f}). Bitte Internet prüfen.")
            continue
        if not treffer:
            print("  Diesen Ort finde ich nicht. Bitte nochmal, z. B. „10115 Berlin“.")
            continue
        lat, lon = float(treffer[0]["lat"]), float(treffer[0]["lon"])
        print(f"  Gefunden: {treffer[0]['display_name'][:90]}")
        if frage("  Stimmt das? (Enter = ja, n = nochmal): ").lower().startswith("n"):
            continue
        (ORDNER / "daten").mkdir(exist_ok=True)
        (ORDNER / "daten" / "heimat.json").write_text(
            json.dumps({"name": ort, "lat": round(lat, 4), "lon": round(lon, 4)}, ensure_ascii=False),
            encoding="utf-8")
        return


def autos_waehlen():
    from corvette.profile import PROFILE
    ids = list(PROFILE)
    print("  Welche Autos sollen gesucht werden?")
    for i, pid in enumerate(ids, 1):
        print(f"    {i} = {PROFILE[pid].name}")
    while True:
        antwort = frage(f"  Nummern eingeben, mehrere mit Komma (z. B. 2 oder 1,2): ")
        nummern = [int(x) for x in re.findall(r"\d+", antwort) if 1 <= int(x) <= len(ids)]
        if nummern:
            break
        print("  Bitte mindestens eine Nummer eingeben.")
    gewaehlt = [ids[n - 1] for n in dict.fromkeys(nummern)]
    datei = ORDNER / "corvette" / "einstellungen.py"
    text = datei.read_text(encoding="utf-8")
    text = re.sub(r"AKTIVE_PROFILE = \[.*\]", "AKTIVE_PROFILE = " + json.dumps(gewaehlt), text)
    datei.write_text(text, encoding="utf-8")
    print("  Gesucht wird: " + ", ".join(PROFILE[p].name for p in gewaehlt))


def vorlagen_anlegen():
    mail = ORDNER / "mail_zugang.txt"
    if not mail.exists():
        adresse = frage("Deine Gmail-Adresse für Benachrichtigungen (Enter = später eintragen): ") or "deine.adresse@gmail.com"
        mail.write_text(
            "# E-Mail-Benachrichtigung bei neuen Corvette C5 (siehe ANLEITUNG.md, \"E-Mail einrichten\")\n"
            "# Ersetze die ... durch dein Google-App-Passwort (16 Buchstaben). Speichern, fertig.\n"
            "# Diese Datei bleibt nur auf deinem PC. Gib das App-Passwort niemandem weiter.\n"
            f"Gmail-Adresse={adresse}\nAn={adresse}\nApp-Passwort=...\n", encoding="utf-8")
    ebay = ORDNER / "ebay_zugang.txt"
    if not ebay.exists():
        ebay.write_text("App-ID=...\nCert-ID=...\n", encoding="utf-8")


def fotos_neu_laden_lassen():
    """Die Fotos waren nicht im Paket – beim ersten Suchlauf werden sie neu geladen."""
    db_datei = ORDNER / "daten" / "corvette.db"
    if db_datei.exists():
        db = sqlite3.connect(db_datei)
        db.execute("UPDATE fahrzeuge SET foto_lokal=NULL")
        db.commit()
        db.close()
    (ORDNER / "daten" / "fotos").mkdir(parents=True, exist_ok=True)


def automatik_einrichten():
    python = Path(sys.executable)
    vbs = ORDNER / "automatisch.vbs"
    vbs.write_text(
        "' Startet den Corvette-Suchlauf unsichtbar. Wird von der Windows-Aufgabenplanung aufgerufen.\n"
        "Dim art, befehl\nart = \"schnell\"\n"
        "If WScript.Arguments.Count > 0 Then art = WScript.Arguments(0)\n"
        f"befehl = \"cmd /c cd /d \"\"{ORDNER}\"\" && \"\"{python}\"\" -X utf8 main.py --nicht-oeffnen\"\n"
        "If art = \"schnell\" Then befehl = befehl & \" --schnell\"\n"
        "befehl = befehl & \" > daten\\automatik_\" & art & \".log 2>&1\"\n"
        "CreateObject(\"WScript.Shell\").Run befehl, 0, True\n", encoding="utf-8")
    ps = f"""
$e1 = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew
$e2 = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 4) -MultipleInstances IgnoreNew
$a1 = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument '"{vbs}" schnell' -WorkingDirectory '{ORDNER}'
$a2 = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument '"{vbs}" alles' -WorkingDirectory '{ORDNER}'
$t1 = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Minutes 30)
$t2 = New-ScheduledTaskTrigger -Daily -At '03:00'
Register-ScheduledTask -TaskName 'Corvette C5 - schnelle Seiten (alle 30 Min)' -Action $a1 -Trigger $t1 -Settings $e1 -Force | Out-Null
Register-ScheduledTask -TaskName 'Corvette C5 - alle Seiten (taeglich 3 Uhr)' -Action $a2 -Trigger $t2 -Settings $e2 -Force | Out-Null
"""
    erg = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                         capture_output=True, text=True)
    if erg.returncode != 0:
        print("  Die automatische Suche konnte nicht eingerichtet werden:", erg.stderr.strip()[:300])
        print("  Du kannst trotzdem jederzeit START.bat doppelklicken.")
        return False
    return True


def main():
    print("=" * 60)
    print("  Corvette-Sucher einrichten")
    print("=" * 60)
    print("\nSchritt 1 von 5: Welche Autos suchst du?")
    autos_waehlen()
    print("\nSchritt 2 von 5: Wohnort (für die Entfernung zu jedem Auto)")
    wohnort_einstellen()
    print("\nSchritt 3 von 5: Benachrichtigungen")
    vorlagen_anlegen()
    fotos_neu_laden_lassen()
    print("\nSchritt 4 von 5: Automatische Suche einrichten ...")
    if automatik_einrichten():
        print("  Fertig: Der PC sucht ab jetzt alle 30 Minuten und täglich um 3 Uhr nachts.")
    print("\nSchritt 5 von 5: Übersicht erzeugen ...")
    subprocess.run([sys.executable, "-X", "utf8", "main.py", "--nur-bericht"], cwd=ORDNER)
    print("\n" + "=" * 60)
    print("  Alles eingerichtet!")
    print("  - Die Übersicht ist jetzt im Browser offen (corvette_angebote.html).")
    print("  - In ca. 5 Minuten startet die erste automatische Suche (unsichtbar).")
    print("  - Die Fotos werden beim ersten großen Suchlauf (nachts) geladen.")
    print("  - Für E-Mail-Meldungen und mobile.de: siehe ANLEITUNG.md")
    print("=" * 60)


if __name__ == "__main__":
    main()
