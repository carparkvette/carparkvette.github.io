"""Liste aller Webseiten, die durchsucht werden.

NEUE SEITE HINZUFÜGEN:
1. Eine neue Datei in diesem Ordner anlegen, z. B. "meineseite.py".
   Sie braucht: NAME, KUERZEL und eine Funktion suchen(melde) -> list[Fahrzeug].
   Vorlage: willhaben.py (nutzt baukasten.fahrzeug_bauen für C5-Prüfung usw.)
2. Unten importieren und in die Liste SEITEN eintragen.
Eine Seite vorübergehend abschalten: Zeile mit # auskommentieren.
"""
from . import (carandclassic, carswitch, corvettetrader, gumtree, marketcheck, mudah, olx_br, one2car, webmotors, proteam, autotrack, sprzedajemy, guloggratis, biltorvet, rkmotors, kupujemprodajem, jofogas, cochescom, custojusto, bilhandel, autotalli, gratka, olxba, autobg, mobilede, automobile_it, autobazar, autoplius, paruvendu, autogidas, kijiji, pistonheads, autoria, carfromjapan, dupont, vettefinders, mercadolibre, olx_ua, tipcars, hagerty, picknbuy24, mercadolibre_ar, mercadolibre_cl, mercadolibre_uy, exchangeandmart, viabovag, kavak, carscoza, bilweb, bonhams, truecar, cochesnet, iseecars, pcarmarket, pickles, marktde, ricardo, carsbg, streetside, corvettemike, autoscout24, autotraderca, carsensor, autovit, bazos_cz, bazos_sk, blocket, bringatrailer, bytbil, carvago, classiccars,
               classictrader, copart, copart_ca, dba, ebay, finn, gaspedaal, goonetex, hasznaltauto, iaai, kleinanzeigen, marktplaats,
               mobilebg, olx_bg, olx_pl, olx_pt, olx_ro, otomoto, polovni, sauto, sbtjapan, sscom, standvirtual, tcv, uscartrader, willhaben, zweitehands)

SEITEN = [
    # USA / Kanada
    uscartrader,
    iaai,            # Unfall-Auktionen
    copart,          # Unfall-Auktionen
    copart_ca,       # Unfall-Auktionen Kanada
    kijiji,          # Kanada (Kleinanzeigen)
    pistonheads,     # Großbritannien
    autoria,         # Ukraine (viele US-Importe)
    carfromjapan,    # Japan-Export (Preis bis Bremerhaven)
    dupont,          # USA (Sport-/Luxus-Händler)
    vettefinders,    # USA (nur Corvettes)
    mercadolibre,    # Mexiko
    olx_ua,          # Ukraine (OLX)
    tipcars,         # Tschechien (Händler)
    hagerty,         # USA (Liebhaber-Auktionen)
    picknbuy24,      # Japan-Export
    mercadolibre_ar, mercadolibre_cl, mercadolibre_uy,   # Südamerika
    exchangeandmart, # UK
    viabovag,        # Niederlande (BOVAG-Händler)
    kavak,           # Mexiko (Händler)
    carscoza,        # Südafrika
    bilweb,          # Schweden (Händler)
    bonhams,         # Auktionshaus weltweit
    truecar,         # USA (nur 1× täglich, Bot-Schutz)
    cochesnet,       # Spanien (nur 1× täglich, Bot-Schutz)
    iseecars,        # USA (nur 1× täglich, Bot-Schutz)
    pcarmarket,      # USA (Online-Auktionen)
    pickles,         # Australien (Auktionen/Festpreis)
    marktde,         # Deutschland (Kleinanzeigen)
    ricardo,         # Schweiz (nur 1× täglich, Bot-Schutz)
    carsbg,          # Bulgarien
    streetside,      # USA (Klassik-/Sportwagenhändler)
    corvettemike,    # USA (Corvette-Spezialhändler)
    autotraderca,    # Kanada, größte Autobörse
    bringatrailer,   # Online-Auktionen
    classiccars,     # Liebhaber-Börse (langsam, ca. 12 Minuten)
    # Deutschland, Österreich, Benelux, EU
    autoscout24,
    mobilede,        # über die E-Mails des mobile.de-Suchauftrags (braucht Gmail-App-Passwort)
    kleinanzeigen,
    ebay,            # eBay.de + eBay Motors – nur mit eigenem Schlüssel (ebay_zugang.txt)
    willhaben,
    marktplaats,
    zweitehands,
    gaspedaal,       # sammelt über 40 niederländische Seiten
    carvago,         # Händlerautos aus ganz Europa (CZ, langsam – nur im großen Lauf)
    classictrader,   # Klassiker-Börse (DE, ganz Europa, auch Auktionen)
    # Südeuropa
    automobile_it,   # Italien (gehört zu mobile.de)
    paruvendu,       # Frankreich
    standvirtual,    # Portugal (wie Otomoto)
    olx_pt,          # Portugal
    olx_pl,          # Polen (OLX)
    # Skandinavien
    blocket,
    finn,
    dba,
    bytbil,          # Schweden, Händler
    # Osteuropa
    otomoto,
    sauto,
    bazos_cz,
    bazos_sk,
    hasznaltauto,    # sperrt manchmal (403) – dann wird sie übersprungen
    olx_ro,
    olx_bg,
    autovit,         # Rumänien (wie Otomoto)
    mobilebg,        # Bulgarien
    autobazar,       # Slowakei
    polovni,         # Serbien
    sscom,           # Lettland
    autoplius,       # Litauen
    autogidas,       # Litauen
    # Japan (Export)
    tcv,             # TCV / tradecarview – Preise ab Hafen (FOB)
    sbtjapan,        # SBT Japan – Preise ab Hafen (FOB)
    carsensor,       # CarSensor – Händler in Japan (Kauf über Export-Vermittler)
    goonetex,        # Goo-net Exchange – Preise ab Hafen (FOB), Jahr = japanische Erstzulassung
    autotrack,       # Niederlande – neu Dez. 2026
    sprzedajemy,     # Polen (Kleinanzeigen) – neu Dez. 2026
    guloggratis,     # Dänemark (Kleinanzeigen) – neu Dez. 2026
    biltorvet,       # Dänemark (Händler) – neu Dez. 2026
    rkmotors,        # USA (Sportwagen-Händler) – neu Dez. 2026
    mudah,           # Malaysia – neu Dez. 2026
    one2car,         # Thailand (1× täglich) – neu Dez. 2026
    carswitch,       # Emirate – neu Dez. 2026
    webmotors,       # Brasilien – neu Dez. 2026
    olx_br,          # Brasilien – neu Dez. 2026
    marketcheck,     # USA (offizielle Schnittstelle, Gratis-Paket, 1× täglich) – neu Dez. 2026
    gumtree,         # UK (Kleinanzeigen, 1× täglich) – neu Dez. 2026
    carandclassic,   # UK/Europa (Liebhaberautos, 1× täglich) – neu Dez. 2026
    corvettetrader,  # USA (Privatanzeigen nur Corvettes) – neu Dez. 2026
    proteam,         # USA (ProTeam Corvette, Händler) – neu Dez. 2026
    kupujemprodajem, # Serbien (Kleinanzeigen) – neu Dez. 2026
    jofogas,         # Ungarn (Kleinanzeigen) – neu Dez. 2026
    cochescom,       # Spanien (coches.com) – neu Dez. 2026
    custojusto,      # Portugal (Kleinanzeigen) – neu Dez. 2026
    bilhandel,       # Dänemark – neu Dez. 2026
    autotalli,       # Finnland – neu Dez. 2026
    gratka,          # Polen – neu Dez. 2026
    olxba,           # Bosnien – neu Dez. 2026
    autobg,          # Bulgarien (auto.bg) – neu Dez. 2026
]

# Schnelle Seiten für den automatischen Lauf alle 30 Minuten (python main.py --schnell).
# Langsame Seiten (uscartrader, IAAI, Copart, ClassicCars, OLX, Hasznaltauto) laufen nur 1× täglich.
SCHNELL = {"bringatrailer", "autotraderca", "tcv", "goonetex", "sbtjapan", "carsensor", "autoscout24", "mobilede", "kleinanzeigen", "ebay", "willhaben", "marktplaats", "zweitehands",
           "gaspedaal", "blocket", "finn", "dba", "bytbil", "otomoto", "sauto", "bazos_cz", "bazos_sk",
           "autovit", "mobilebg", "autobazar", "polovni", "sscom", "standvirtual", "classictrader", "automobile_it", "olx_pt", "olx_pl", "autotrack", "sprzedajemy", "guloggratis", "biltorvet", "rkmotors", "corvettetrader", "proteam", "kupujemprodajem", "jofogas", "cochescom", "custojusto", "bilhandel", "autotalli", "gratka", "olxba", "autobg", "autoplius", "paruvendu", "autogidas", "pistonheads", "kijiji", "autoria"}
