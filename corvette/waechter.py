"""Der Wächter: prüft nach jedem Suchlauf automatisch, ob alles so hinhaut wie erwartet.

Für jedes Auto, das online ist:
  1. Erkennung des eigenen Reiters noch einmal laufen lassen (mit dem gespeicherten Baujahr).
  2. Passt es nicht mehr, aber SICHER in einen anderen Reiter derselben Marke -> dorthin verschieben
     (z. B. ein getunter S4 B8 mit 430 PS, der früher im B9-Reiter landete).
  3. Ist es eindeutig falsch (andere Marke, Teile, Umbau, Diesel …) -> herausnehmen.
  4. Weitere Plausibilitätsprüfungen, die nur gemeldet werden (Prüfbericht auf der Seite):
     Baujahr außerhalb des Reiters, Beschreibung gehört zu einer anderen Anzeige, Z06 als Cabrio,
     Reiter hat plötzlich viel weniger Autos als beim letzten Lauf.

Ergebnis: Tabelle `waechter` (letzter Bericht) und `waechter_zahlen` (Anzahl je Reiter und Lauf).
"""
import json
import re
import time

from . import inserat_text, profile

# Eindeutige Ausschlussgründe: solche Einträge sind sicher falsch (nicht nur "kein Baujahr")
KLAR_FALSCH = ("andere Marke", "kein Audi", "Teile-Anzeige", "A6 ohne 4.0", "im Titel – eher", "kein S4 im Titel",
               "kein S5 im Titel", "kein S6 im Titel", "andere Generation/Motor", "RS6", "RS-Modell", "RS4", "B9-Hinweis",
               "B8-Hinweis", "Diesel", "-Optik/Umbau", "kleinerem Motor", "kein echter Sportmotor", "VIN: andere Generation",
               "Umbau", "A4 – kein echter", "Mach-E", "Gran Turismo", "kein Mustang", "nennt andere Modelle")
# Gründe, bei denen sich ein Blick in einen anderen Reiter lohnt (Generation/Baujahr/Motor passt nicht)
ANDERER_REITER = ("B8", "B9", "Kompressor/V8", "noch B8", "eher B9", "kein S4 B8", "kein S5 B8", "außerhalb", "Modelljahr",
                  "Erstzulassung", "Jahr in der Beschreibung", "Vor-Facelift", "VIN", "Benziner", "Diesel", "G-Reihe",
                  "kein 535i", "kein 540i", "kein 530d", "kein S550", "kein S4 B5", "andere Generation", "PS")


def _tabellen(db):
    db.execute("CREATE TABLE IF NOT EXISTS waechter (schluessel TEXT, profil TEXT, art TEXT, text TEXT, titel TEXT, link TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS waechter_zahlen (zeit TEXT, profil TEXT, anzahl INTEGER)")


def _ps_neu(ps, text):
    """Wie main._ps_pruefen: alte, aus dem Text gelesene PS neu lesen."""
    from .seiten.werkzeug import ps_aus_text
    if not ps:
        return None
    alt = re.search(r"(\d{2,3})\s*(?:PS|hp|HP|ch|CV|pk|KM|LE|hk)\b", text or "")
    if alt and int(alt.group(1)) == ps:
        return ps_aus_text(text)
    return ps


def pruefen(db, melde=print) -> dict:
    _tabellen(db)
    db.execute("DELETE FROM waechter")
    texte = inserat_text.alle(db)
    verschoben = weg = gemeldet = 0
    aktive = {p.id: p for p in profile.aktive()} if profile.FAMILIE is None else {p.id: p for p in profile.PROFILE.values()}
    for pid, p in aktive.items():
        profile.FAMILIE = p.familie
        nachbarn = [q for q in aktive.values() if q.familie == p.familie and q.id != pid]
        zeilen = db.execute("SELECT schluessel, titel, beschreibung, vin, ps, baujahr, link, variante, land "
                            "FROM fahrzeuge WHERE profil=? AND online=1", (pid,)).fetchall()
        for schluessel, titel, kurz, vin, ps, baujahr, link, variante, land in zeilen:
            titel, kurz = titel or "", kurz or ""
            ps = _ps_neu(ps, f"{titel} {kurz}")
            angaben = dict(titel=titel, text=kurz, modell="", vin=vin or "", modelljahr=baujahr, ps=ps)
            ok, grund = p.einstufen(**angaben)

            def melden(art, text):
                nonlocal gemeldet
                db.execute("INSERT INTO waechter VALUES (?,?,?,?,?,?)", (schluessel, pid, art, text, titel, link))
                gemeldet += 1

            if not ok:
                # 1. passt es sicher in einen anderen Reiter?
                ziel = None
                if any(g in grund for g in ANDERER_REITER):
                    for q in nachbarn:
                        ok2, grund2 = q.einstufen(**angaben)
                        if ok2 == "sicher":
                            ziel = (q, grund2)
                            break
                if ziel:
                    db.execute("UPDATE fahrzeuge SET profil=?, c5_sicherheit=?, c5_grund=? WHERE schluessel=?",
                               (ziel[0].id, "sicher", ziel[1], schluessel))
                    melden("verschoben", f"{grund} → in „{ziel[0].kurz}“ verschoben ({ziel[1]})")
                    verschoben += 1
                    continue
                # 2. eindeutig falsch?
                if any(g in grund for g in KLAR_FALSCH):
                    db.execute("UPDATE fahrzeuge SET online=0, offline_seit=datetime('now') WHERE schluessel=?", (schluessel,))
                    melden("entfernt", grund)
                    weg += 1
                    continue
            # 3. Plausibilität (nur melden)
            if baujahr and p.modelljahre and not (min(p.modelljahre) - 1 <= baujahr <= max(p.modelljahre) + 1):
                melden("prüfen", f"Baujahr {baujahr} liegt außerhalb {min(p.modelljahre)}–{max(p.modelljahre)}")
            voll = texte.get(schluessel, ("", []))[0]
            if voll and not inserat_text.passt_zu(voll, kurz, db_quelle(db, schluessel)):
                melden("prüfen", "Gespeicherte Beschreibung gehört vermutlich zu einer anderen Anzeige (wird nicht angezeigt)")
            if pid in ("c5", "c6") and "Z06" in (variante or ""):
                from .seiten.baukasten import variante as vette_variante
                neu = vette_variante(f"{titel} {kurz}", titel=titel)
                if neu != variante:
                    db.execute("UPDATE fahrzeuge SET variante=? WHERE schluessel=?", (neu, schluessel))
                    melden("korrigiert", f"Variante „{variante}“ → „{neu}“ (Z06 stand nur als Zubehör/Cabrio im Text)")
    profile.FAMILIE = None

    # 4. Anzahl je Reiter mit dem letzten Lauf vergleichen
    jetzt = time.strftime("%Y-%m-%dT%H:%M:%S")
    zahlen = dict(db.execute("SELECT profil, count(*) FROM fahrzeuge WHERE online=1 GROUP BY profil").fetchall())
    for pid, p in aktive.items():
        vorher = db.execute("SELECT anzahl FROM waechter_zahlen WHERE profil=? ORDER BY zeit DESC LIMIT 1", (pid,)).fetchone()
        n = zahlen.get(pid, 0)
        if vorher and vorher[0] >= 30 and n < vorher[0] * 0.6:
            db.execute("INSERT INTO waechter VALUES (?,?,?,?,?,?)", ("", pid, "warnung",
                       f"Reiter „{p.kurz}“ hat nur noch {n} Autos (letzter Lauf: {vorher[0]}) – Suchseite gesperrt oder Erkennung kaputt?", "", ""))
        db.execute("INSERT INTO waechter_zahlen VALUES (?,?,?)", (jetzt, pid, n))
    db.execute("DELETE FROM waechter_zahlen WHERE zeit < datetime('now', '-30 days')")
    db.commit()
    melde(f"\n  Wächter: {verschoben} in den richtigen Reiter verschoben, {weg} falsche entfernt, "
          f"{gemeldet - verschoben - weg} Hinweise zum Prüfen")
    return {"verschoben": verschoben, "entfernt": weg}


_QUELLE = {}


def db_quelle(db, schluessel):
    if not _QUELLE:
        _QUELLE.update(db.execute("SELECT schluessel, quelle FROM fahrzeuge").fetchall())
    return _QUELLE.get(schluessel, "")


def bericht(db) -> dict:
    """Für die Seite: letzter Prüfbericht, gruppiert je Reiter."""
    _tabellen(db)
    aus = {}
    for schluessel, pid, art, text, titel, link in db.execute("SELECT * FROM waechter"):
        aus.setdefault(pid, []).append([art, text, titel, link])
    return aus
