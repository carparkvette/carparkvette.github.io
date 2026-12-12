"""Bewertung der Angebote: Import-Rechner, Schnäppchen-Erkennung und Markt-Statistik."""
import re
import statistics
from datetime import datetime, timedelta

from . import einstellungen as E

# Für Autos aus diesen Ländern fallen keine Einfuhrkosten an (EU-Binnenmarkt)
EU = {"Deutschland", "Österreich", "Niederlande", "Belgien", "Luxemburg", "Frankreich", "Italien", "Spanien",
      "Portugal", "Polen", "Tschechien", "Slowakei", "Ungarn", "Rumänien", "Bulgarien", "Schweden",
      "Dänemark", "Finnland", "Kroatien", "Slowenien", "Lettland", "Litauen", "Estland", "Griechenland",
      "Irland"}
AUKTIONSHAEUSER = {"copart", "copart_ca", "iaai"}
SCHADEN = {"Totalschaden / Salvage", "Unfall / Schaden", "Defekt / Bastlerfahrzeug"}


def import_kosten(land: str, preis_eur, quelle: str, baujahr) -> dict | None:
    """Schätzt, was ein Auto von außerhalb der EU fertig zugelassen in Deutschland kostet.
    Gibt None zurück für EU-Autos (keine Einfuhrkosten) oder wenn der Preis fehlt."""
    if not preis_eur or not land or land in EU or land == "?":
        return None
    usa = land in ("USA", "Kanada")
    gebuehr = 0
    if quelle in AUKTIONSHAEUSER:
        gebuehr = E.AUKTION_GEBUEHR_USA
    elif quelle == "bringatrailer":
        gebuehr = min(preis_eur * 0.05, 6500)        # 5 % Käuferprovision, gedeckelt
    transport = (E.IMPORT_TRANSPORT_JAPAN if land in ("Japan", "Australien", "Neuseeland", "Malaysia", "Thailand", "Emirate", "Brasilien")
                 else E.IMPORT_TRANSPORT_USA if usa else E.IMPORT_TRANSPORT_EUROPA)
    oldtimer = baujahr and datetime.now().year - baujahr >= E.OLDTIMER_AB_JAHREN
    zollsatz, eustsatz = (0.0, 0.07) if oldtimer else (E.IMPORT_ZOLL, E.IMPORT_EUST)
    zollwert = preis_eur + gebuehr + transport       # Zoll wird auf Preis + Transport berechnet
    zoll = zollwert * zollsatz
    eust = (zollwert + zoll) * eustsatz
    umbau = E.IMPORT_UMBAU_USA if usa else E.IMPORT_UMBAU_EUROPA
    gesamt = zollwert + zoll + eust + umbau
    return {"gesamt": round(gesamt), "teile": [
        ["Kaufpreis", round(preis_eur)], ["Auktions-/Maklergebühr", round(gebuehr)],
        ["Transport", transport], [f"Zoll {round(zollsatz * 100)} %", round(zoll)],
        [f"Einfuhrumsatzsteuer {round(eustsatz * 100)} %", round(eust)],
        ["Umbau, Gutachten, TÜV, Zulassung" if usa else "TÜV-Abnahme, Zulassung", umbau]],
        "oldtimer": bool(oldtimer)}


def vergleichspreis(a: dict):
    """Preis 'fertig in Deutschland' – bei Importen inkl. aller Kosten."""
    return a["imp"]["gesamt"] if a.get("imp") else a.get("e")


def _ist_z06(a):
    return "Z06" in (a.get("va") or "") or "z06" in (a.get("t") or "").lower()


# Import-/Auktionsangebote: der Preis ist meist ein Startpreis/Gebot ohne Transport, Reparatur und Zoll
IMPORT_ANGEBOT = re.compile(r"w drodze do polski|do sprowadzenia z usa|\bauto4sale\b|jetzt in der auktion|"
                            r"go on (?:timed )?online auction|в момента пътува|на път за българия", re.I)
# Besondere Varianten werden nur untereinander verglichen (eine Z06 ist kein Maßstab für eine normale C6)
SONDER = ("ZR1", "Z06", "Grand Sport", "GT500", "GT350", "Mach 1", "Bullitt", "Boss", "California Special",
          "M550d", "Competition", "Black Edition")
GUENSTIG, TEUER, UNPLAUSIBEL = -10, 10, -40   # Prozent zum Marktwert


def _klasse(a):
    va = a.get("va") or ""
    if _ist_z06(a) and "ZR1" not in va:
        return (a.get("pr"), "Z06")
    return (a.get("pr"), next((s for s in SONDER if s.lower() in va.lower()), ""))


def _region(a):
    """US-/kanadische Autos haben einen eigenen Markt: dort mit US-Autos vergleichen, nicht mit Europa."""
    return "us" if a.get("la") in ("USA", "Kanada") else "eu"


def _km_ok(a):
    return a.get("km") is not None and (a["km"] >= 500 or (a.get("j") or 0) >= datetime.now().year - 1)


def schnaeppchen_bewerten(autos: list[dict]) -> None:
    """Preis-Ampel: vergleicht jedes Auto mit ähnlichen Autos (gleiche Variante, Baujahr ±1, ähnliche km,
    gleicher Zustand) und setzt
      a["mw"] Marktwert (Median, fertig in Deutschland), a["vn"] Anzahl Vergleichsautos,
      a["pa"] Ampel: "g" günstig, "f" fair, "t" teuer, "?" auffällig billig (prüfen), "i" Import-/Auktionsangebot,
      a["ab"] Abweichung in % (nur intern zum Sortieren; NICHT bei "?" und "i").
    Ausreißer (Platzhalter, Anzahlungen, Importpreise) und Mehrfach-Inserate desselben Autos
    verfälschen den Marktwert nicht: sie zählen nicht zur Vergleichsbasis bzw. nur einmal."""
    for a in autos:
        for k in ("mw", "ab", "vn", "pa"):
            a.pop(k, None)
        if a["on"] and a["ak"] != "Auktion" and IMPORT_ANGEBOT.search(f"{a.get('t') or ''} {(a.get('b') or '')[:1500]}"):
            a["pa"] = "i"
    kandidaten = [a for a in autos if a["on"] and a["ak"] != "Auktion" and a.get("pa") != "i" and vergleichspreis(a)
                  and vergleichspreis(a) >= 3000 and a.get("j") and _km_ok(a)]
    # je Gruppe (dasselbe Auto auf mehreren Seiten) nur ein Inserat als Vergleich
    basis, gesehen = [], set()
    for a in kandidaten:
        if a.get("gr") is None or a["gr"] not in gesehen:
            gesehen.add(a.get("gr"))
            basis.append(a)
    nach_klasse = {}
    for b in basis:
        nach_klasse.setdefault((_klasse(b), b["z"] in SCHADEN, _region(b)), []).append(b)

    def marktwert(a, pool):
        km_spanne = max(25000, a["km"] * 0.3)
        for jahre, faktor in ((1, 1), (2, 1.6)):
            # nicht mit sich selbst (bzw. demselben Auto auf einer anderen Seite) vergleichen
            gleiche = [vergleichspreis(b) for b in pool
                       if b is not a and (a.get("gr") is None or b.get("gr") != a.get("gr"))
                       and abs(b["j"] - a["j"]) <= jahre and abs(b["km"] - a["km"]) <= km_spanne * faktor
                       and (not a.get("vin") or b.get("vin") != a.get("vin"))]
            if len(gleiche) >= 6:
                return statistics.median(gleiche), len(gleiche)
        return None, 0

    # 1. Durchgang: grobe Marktwerte -> Ausreißer aus der Vergleichsbasis entfernen
    for schl, pool in nach_klasse.items():
        sauber = []
        for b in pool:
            mw, _ = marktwert(b, pool)
            if not mw or 0.55 <= vergleichspreis(b) / mw <= 1.9:
                sauber.append(b)
        nach_klasse[schl] = sauber
    # 2. Durchgang: jedes Auto gegen die bereinigte Basis
    for a in kandidaten:
        mw, n = marktwert(a, nach_klasse.get((_klasse(a), a["z"] in SCHADEN, _region(a)), []))
        if not mw:   # zu wenige Vergleichsautos in der eigenen Region -> alle Regionen (Preis fertig in DE)
            mw, n = marktwert(a, [b for r in ("us", "eu") for b in nach_klasse.get((_klasse(a), a["z"] in SCHADEN, r), [])])
        if not mw:
            continue
        ab = round((vergleichspreis(a) - mw) / mw * 100)
        a["mw"], a["vn"] = round(mw), n
        if ab <= UNPLAUSIBEL:
            a["pa"] = "?"
            continue
        a["ab"] = ab
        a["pa"] = "g" if ab <= GUENSTIG else "t" if ab >= TEUER else "f"


def markt_statistik(autos: list[dict], jahre_bereich=range(1997, 2005)) -> dict:
    """Mittlere Preise (Median, fertig in Deutschland) pro Baujahr – Europa und USA getrennt –
    und Entwicklung der letzten Wochen."""
    gut = [a for a in autos if a["ak"] != "Auktion" and a["z"] not in SCHADEN and vergleichspreis(a)
           and vergleichspreis(a) >= 3000 and a.get("j")]

    def med(werte):
        return round(statistics.median(werte)) if werte else None

    jahre = []
    for j in jahre_bereich:
        eu = [vergleichspreis(a) for a in gut if a["on"] and a["j"] == j and a["la"] in EU]
        us = [vergleichspreis(a) for a in gut if a["on"] and a["j"] == j and a["la"] in ("USA", "Kanada")]
        km = [a["km"] for a in gut if a["on"] and a["j"] == j and a.get("km")]
        jahre.append({"j": j, "eu": med(eu), "eun": len(eu), "us": med(us), "usn": len(us),
                      "us_kauf": med([a["e"] for a in gut if a["on"] and a["j"] == j and a["la"] in ("USA", "Kanada")]),
                      "km": med(km)})
    # Wochenverlauf: welche Autos waren an jedem Sonntag der letzten 12 Wochen online?
    wochen = []
    heute = datetime.now()
    for w in range(11, -1, -1):
        stichtag = (heute - timedelta(weeks=w)).isoformat(timespec="seconds")
        da = [a for a in gut if (a.get("gef") or "9") <= stichtag and (not a.get("off") or a["off"] > stichtag)]
        if not da:
            continue
        wochen.append({"datum": stichtag[:10], "n": len(da),
                       "eu": med([vergleichspreis(a) for a in da if a["la"] in EU]),
                       "us": med([vergleichspreis(a) for a in da if a["la"] in ("USA", "Kanada")])})
    # Tagesverlauf der letzten 60 Tage – mit dem Preis, der an dem Tag galt (aus dem Preisverlauf)
    def preis_am(a, tag):
        pv = [p for p in a.get("pv") or [] if p.get("preis") is not None and p["datum"][:10] <= tag[:10]]
        if not pv or not a.get("p"):
            return vergleichspreis(a)
        return vergleichspreis(a) * pv[-1]["preis"] / a["p"]

    tage = []
    for d in range(59, -1, -1):
        stichtag = (heute - timedelta(days=d)).isoformat(timespec="seconds")
        da = [a for a in gut if (a.get("gef") or "9")[:19] <= stichtag and (not a.get("off") or a["off"][:19] > stichtag)]
        if len(da) < 5:
            continue
        tage.append({"datum": stichtag[:10], "n": len(da),
                     "eu": med([preis_am(a, stichtag) for a in da if a["la"] in EU]),
                     "us": med([preis_am(a, stichtag) for a in da if a["la"] in ("USA", "Kanada")])})
    return {"jahre": jahre, "wochen": wochen, "tage": tage}
