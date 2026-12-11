"""Seiten-Modul für CAR FROM JAPAN (Export aus Japan, Preise inkl. Verschiffung nach Bremerhaven).

Die Modellseite /cheap-used-<marke>-<modell>-for-sale?page=N enthält die Autos im
Next.js-Datenstrom (self.__next_f, 50 pro Seite). robots.txt erlaubt die Seiten.
"""
import json
import re

from .. import profile
from .baukasten import fahrzeug_bauen
from .werkzeug import SeitenFehler, abrufen

NAME = "CAR FROM JAPAN"
KUERZEL = "carfromjapan"
BASIS = "https://carfromjapan.com"


def _autos(h: str) -> tuple[list, int]:
    s = "".join(json.loads('"' + m + '"') for m in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', h))
    autos, gesehen = [], set()
    for m in re.finditer(r'"cfjNo":"CFJ\d+"', s):
        tiefe, i = 0, m.start()
        while i > 0:
            i -= 1
            if s[i] == "}":
                tiefe += 1
            elif s[i] == "{":
                if tiefe == 0:
                    break
                tiefe -= 1
        try:
            o, _ = json.JSONDecoder().raw_decode(s[i:])
        except ValueError:
            continue
        if o.get("id") and o["id"] not in gesehen:
            gesehen.add(o["id"])
            autos.append(o)
    gesamt = re.search(r'"totalCount":(\d+)', s)
    return autos, int(gesamt.group(1)) if gesamt else 0


def suchen(melde=print):
    pfad = f"{BASIS}/cheap-used-{profile.F('marke')}-{profile.F('modell')}-for-sale"
    funde, gelesen, gesamt = {}, 0, 0
    for seite in range(1, 20):
        try:
            h = abrufen(pfad + (f"?page={seite}" if seite > 1 else ""))
        except SeitenFehler:
            if seite == 1:
                raise
            break
        autos, gesamt = _autos(h)
        for a in autos:
            fz = _umwandeln(a)
            if fz:
                funde[fz.schluessel] = fz
        gelesen += len(autos)
        if not autos or gelesen >= gesamt:
            break
    melde(f"  {gelesen} von {gesamt} Autos gelesen")
    return list(funde.values())


def _umwandeln(a: dict):
    if a.get("availability") not in (None, "instock"):
        return None
    angebot = a.get("offer") or {}
    preis = angebot.get("priceUSD") or a.get("priceUSD")
    bild = a.get("imagePreview") or {}
    ez = f"{a['registrationMonth']:02d}/{a['registrationYear']}" if a.get("registrationYear") and a.get("registrationMonth") else ""
    lenkung = "Rechtslenker" if a.get("steeringKey") == "RIGHT" else "Linkslenker" if a.get("steeringKey") == "LEFT" else ""
    hinweis = (f"Preis bis {angebot.get('port')} ({angebot.get('country')}) inkl. Verschiffung"
               if angebot.get("port") else "Preis FOB Japan")
    return fahrzeug_bauen(
        quelle=KUERZEL, quell_id=a["id"], titel=a.get("title") or "", link=BASIS + (a.get("carUrl") or ""),
        land_code="JP", preis=preis, waehrung="USD", km=a.get("mileage"), modelljahr=a.get("year"),
        erstzulassung=ez, modell=f"{a.get('makeName', '')} {a.get('modelName', '')} {a.get('modelCode', '')}",
        beschreibung=f"{hinweis} · {lenkung} · Zustandsnote {((a.get('inspectionGrade') or {}).get('display')) or '–'} · "
                     f"{a.get('bodyTypeKey') or ''} {a.get('colorKey') or ''} {a.get('fuelKey') or ''}",
        vin=(a.get("VIN") or "").replace("*", ""),
        fotos=[f"https://{bild['cdnUri']}/{bild['filename']}"] if bild.get("filename") and bild.get("cdnUri") else [],
        hubraum=round(a["displacement"] / 1000, 1) if a.get("displacement") else None,
        getriebe={"AUTOMATIC": "Automatik", "MANUAL": "Schaltgetriebe"}.get(a.get("transmissionKey"), ""),
    )
