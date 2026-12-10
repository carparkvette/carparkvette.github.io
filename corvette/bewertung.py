"""Bewertung der Angebote: Import-Rechner, Schnäppchen-Erkennung und Markt-Statistik."""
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
    transport = (E.IMPORT_TRANSPORT_JAPAN if land in ("Japan", "Australien", "Neuseeland")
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


def schnaeppchen_bewerten(autos: list[dict]) -> None:
    """Vergleicht jedes Auto mit ähnlichen Autos (Baujahr ±1, ähnliche km, gleicher Zustand,
    Z06 nur mit Z06) und setzt a["mw"] (Marktwert) und a["ab"] (Abweichung in %).
    Auktionen werden nicht bewertet, weil das aktuelle Gebot noch nicht der Endpreis ist."""
    basis = [a for a in autos if a["on"] and a["ak"] != "Auktion" and vergleichspreis(a)
             and vergleichspreis(a) >= 3000 and a.get("j") and a.get("km")]
    for a in basis:
        schaden = a["z"] in SCHADEN
        km_spanne = max(30000, a["km"] * 0.35)
        gleiche =[vergleichspreis(b) for b in basis
                   if b is not a and (not a.get("vin") or b.get("vin") != a.get("vin"))
                   and abs(b["j"] - a["j"]) <= 1 and abs(b["km"] - a["km"]) <= km_spanne
                   and (b["z"] in SCHADEN) == schaden and _ist_z06(b) == _ist_z06(a)
                   and b.get("pr") == a.get("pr")]
        if len(gleiche) >= 6:
            mw = statistics.median(gleiche)
            a["mw"] = round(mw)
            a["ab"] = round((vergleichspreis(a) - mw) / mw * 100)
            a["vn"] = len(gleiche)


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
