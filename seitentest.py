"""Testet die fertige Webseite, bevor sie veröffentlicht wird (läuft in der Cloud nach jedem Suchlauf).

Für jeden Reiter: Seite in Handy-Breite (390 px) im Test-Browser öffnen und prüfen
  - Programmfehler (JavaScript)?
  - ragt etwas über den Bildschirmrand?
  - erscheinen Autos (wenn der Reiter welche hat)?
Ergebnis: <ordner>/seitentest.json – die Seite zeigt es in der „Selbstprüfung“ an.

Aufruf: python seitentest.py _site [pfad-zum-browser]
"""
import functools
import http.server
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ordner = Path(sys.argv[1]).resolve()
browser = sys.argv[2] if len(sys.argv) > 2 else (shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser"))
PORT = 8799

TEST = """<html><body><iframe id=f style='width:390px;height:900px;border:0'></iframe><pre id=out>warte</pre>
<script>
try { localStorage.setItem('c5-profil', '%(pr)s'); } catch (e) {}
var f = document.getElementById('f');
f.src = 'index.html?seitentest=1';
setTimeout(function () {
  var d = f.contentDocument, w = d.documentElement;
  var erg = {karten: d.querySelectorAll('article, .karte').length, breite: w.scrollWidth, bildschirm: w.clientWidth,
             reiter: d.querySelectorAll('.marke-tab').length, fehler: (f.contentWindow.__fehler || [])};
  document.getElementById('out').textContent = 'ERGEBNIS' + JSON.stringify(erg) + 'ENDE';
}, 10000);
</script></body></html>"""


def main():
    ergebnis = {"zeit": time.strftime("%Y-%m-%dT%H:%M:%S"), "ok": True, "probleme": [], "reiter": {}}
    if not browser:
        ergebnis["probleme"].append("Kein Test-Browser gefunden – Seitentest übersprungen")
        (ordner / "seitentest.json").write_text(json.dumps(ergebnis, ensure_ascii=False), encoding="utf-8")
        return
    html = (ordner / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const ANZAHL = (\{[^;]*\});", html)
    anzahl = json.loads(m.group(1)) if m else {}
    ids = sorted(p.name[6:-3] for p in ordner.glob("daten_*.js") if not p.name.endswith("_x.js"))
    class Leise(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Leise, directory=str(ordner)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    profil_ordner = Path(tempfile.mkdtemp())
    try:
        for pr in ids:
            datei = ordner / f"_seitentest_{pr}.html"
            datei.write_text(TEST % {"pr": pr}, encoding="utf-8")
            try:
                aus = subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={profil_ordner}",
                                      "--virtual-time-budget=14000", "--window-size=420,920", "--dump-dom",
                                      f"http://127.0.0.1:{PORT}/{datei.name}"], capture_output=True, text=True, timeout=120)
                m = re.search(r"ERGEBNIS(.*?)ENDE", aus.stdout, re.S)
                erg = json.loads(m.group(1).replace("&quot;", '"')) if m else None
            except Exception as f:  # noqa: BLE001
                erg = None
                ergebnis["probleme"].append(f"{pr}: Test-Browser lief nicht ({type(f).__name__})")
            finally:
                datei.unlink(missing_ok=True)
            ergebnis["reiter"][pr] = erg
            if erg is None:
                ergebnis["probleme"].append(f"Reiter {pr}: Seite hat nicht fertig geladen")
                continue
            if erg["fehler"]:
                ergebnis["probleme"].append(f"Reiter {pr}: Programmfehler auf der Seite: {erg['fehler'][0][:120]}")
            if erg["breite"] > erg["bildschirm"] + 2:
                ergebnis["probleme"].append(f"Reiter {pr}: auf dem Handy {erg['breite'] - erg['bildschirm']} px zu breit")
            if anzahl.get(pr, 0) > 0 and erg["karten"] == 0:
                ergebnis["probleme"].append(f"Reiter {pr}: {anzahl[pr]} Autos gespeichert, aber keine angezeigt")
    finally:
        server.shutdown()
        shutil.rmtree(profil_ordner, ignore_errors=True)
    ergebnis["ok"] = not ergebnis["probleme"]
    (ordner / "seitentest.json").write_text(json.dumps(ergebnis, ensure_ascii=False), encoding="utf-8")
    print(f"Seitentest: {len(ids)} Reiter geprüft – " + ("alles in Ordnung" if ergebnis["ok"] else "; ".join(ergebnis["probleme"])))


if __name__ == "__main__":
    main()
