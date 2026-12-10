"""Teile-Finder Audi S4 B8 / B8.5 – PROTOTYP.

Lädt die Kataloge großer Tuning-Shops, behält nur Teile, die auf den S4 B8 / B8.5
passen, sortiert sie in Kategorien und baut die Seite teile.html.

Aufruf:  python teile_suche.py            (alle Shops)
         python teile_suche.py --nur-seite (nur Seite neu bauen aus daten/teile.json)
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from corvette.waehrung import in_euro
from teile import kategorien, passform, seite, shopify

ORDNER = Path(__file__).parent
DATEN = ORDNER / "daten" / "teile.json"
ROH = ORDNER / "daten" / "teile_roh"   # Shop-Kataloge (zum Neu-Auswerten ohne erneutes Laden)

# (Domain, Name, Land-Code, max. Katalogseiten à 250 Produkte)
SHOPS = [
    ("jackalmotorsports.com", "Jackal Motorsports", "US", 20),
    ("www.awe-tuning.com", "AWE Tuning", "US", 20),
    ("performancebyie.com", "Integrated Engineering", "US", 20),
    ("blackforestindustries.com", "Black Forest Industries", "US", 80),
    ("www.urotuning.com", "UroTuning", "US", 120),
    ("www.kiesmotorsports.com", "Kies Motorsports", "US", 60),
    ("www.shopdap.com", "Deutsche Auto Parts", "US", 60),
    ("neuspeed.com", "NEUSPEED", "US", 20),
    ("maxtondesign.com", "Maxton Design", "PL", 60),
    ("karbelcarbon.com", "Karbel Carbon", "US", 20),
    ("autotecknic.com", "AutoTecknic", "US", 40),
]
EU = {"DE", "AT", "NL", "BE", "PL", "CZ", "FR", "IT", "ES", "DK", "SE", "FI", "PT", "IE", "LU", "SK", "SI", "HU", "RO", "BG", "HR", "LT", "LV", "EE", "GR"}


def _text(html: str) -> str:
    import html as h
    import re
    return " ".join(h.unescape(re.sub(r"<[^>]+>", " ", html or "")).split())


def teil_bauen(p: dict, domain: str, shop: str, land: str, waehrung: str) -> dict | None:
    beschreibung = _text(p.get("body_html"))
    tags = p.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    kat = kategorien.kategorie(p["title"], p.get("product_type") or "", tags)
    pf = passform.pruefen(p["title"], tags, p.get("product_type") or "", beschreibung,
                          motorteil=kat in passform.MOTOR_KATEGORIEN)
    if not pf:
        return None
    varianten = p.get("variants") or []
    lieferbar = [v for v in varianten if v.get("available")]
    basis = lieferbar or varianten
    preise = [float(v["price"]) for v in basis if v.get("price") not in (None, "")]
    if not preise or min(preise) <= 1:
        return None   # Platzhalter / "Preis auf Anfrage"
    preis = min(preise)
    v0 = min(basis, key=lambda v: float(v.get("price") or 1e9))
    alt = float(v0["compare_at_price"]) if v0.get("compare_at_price") else None
    bilder = p.get("images") or []
    hin = kategorien.hinweise(p["title"], beschreibung)
    euro = in_euro(preis, waehrung)
    return {
        "id": f"{domain}:{p['id']}", "t": p["title"].strip(), "s": shop, "la": land,
        "l": f"https://{domain}/products/{p['handle']}",
        "img": (bilder[0]["src"] + ("&" if "?" in bilder[0]["src"] else "?") + "width=500") if bilder else "",
        "p": preis, "w": waehrung, "e": round(euro) if euro else None,
        "alt": alt if alt and alt > preis else None,
        "v": bool(lieferbar), "n": len(varianten),
        "k": kat, "m": (p.get("vendor") or "").strip(), "typ": p.get("product_type") or "",
        "pa": pf["passt"], "vfl": pf["vfl"], "fl": pf["fl"], "ka": pf["karosse"], "pg": pf["grund"],
        "ca": hin["carbon"], "abe": hin["abe"], "renn": hin["renn"], "geb": hin["gebraucht"],
        "eu": land in EU, "b": beschreibung[:400],
        "neu": (p.get("published_at") or p.get("created_at") or "")[:10],
    }


def suchen():
    teile, stand = [], []
    for domain, name, land, max_seiten in SHOPS:
        t = time.time()
        roh = ROH / f"{domain}.json"
        try:
            if "--aus-cache" in sys.argv and roh.exists():
                w, produkte = json.loads(roh.read_text(encoding="utf-8"))
            else:
                w = shopify.waehrung(domain)
                produkte = shopify.katalog(domain, max_seiten)
                ROH.mkdir(parents=True, exist_ok=True)
                roh.write_text(json.dumps([w, produkte], ensure_ascii=False), encoding="utf-8")
        except Exception as fehler:
            print(f"  {name}: FEHLER {fehler}")
            stand.append({"s": name, "ok": False, "n": 0, "fehler": str(fehler)[:120]})
            continue
        gefunden = [x for x in (teil_bauen(p, domain, name, land, w) for p in produkte) if x]
        teile += gefunden
        print(f"  {name}: {len(produkte)} Produkte, {len(gefunden)} passen auf S4 B8/B8.5 ({w}, {time.time() - t:.0f}s)")
        stand.append({"s": name, "ok": True, "n": len(gefunden), "ges": len(produkte), "la": land})
    DATEN.parent.mkdir(exist_ok=True)
    DATEN.write_text(json.dumps({"zeit": datetime.now().strftime("%d.%m.%Y %H:%M"), "teile": teile, "shops": stand},
                                ensure_ascii=False), encoding="utf-8")


def main():
    if "--nur-seite" not in sys.argv:
        suchen()
    d = json.loads(DATEN.read_text(encoding="utf-8"))
    datei = seite.bauen(d, ORDNER / "teile.html")
    print(f"Fertig: {len(d['teile'])} Teile -> {datei}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
