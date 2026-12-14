"""Erzeugt die HTML-Übersichtsseite mit allen gespeicherten Fahrzeugen.

Die Seite ist EINE Datei mit eingebauten Daten. Filtern und Sortieren
passiert direkt im Browser – auch auf dem Handy.
"""
import json
import os
import html as html_lib
import re
from datetime import datetime, timedelta
from pathlib import Path

from . import ausstattung, ausstattung_c7, bewertung, datenbank, fotocheck, inserat_text, merkmale, profile, uebersetzen, vin, waehrung, bildki
from . import einstellungen as E
from .einstellungen import BERICHT_DATEI, FOTO_ORDNER, HEIMAT_NAME, PROJEKT_ORDNER
from .entfernung import luftlinie_km
from .zustand import bestimme_zustand
from .seiten import SEITEN

QUELLEN_NAMEN = {s.KUERZEL: s.NAME for s in SEITEN} | {"mobilede_web": "mobile.de"}

# Seiten, die Programme sperren – hier nur als Link zum selbst Nachschauen.
# Tipp: Auf diesen Seiten einen kostenlosen E-Mail-Suchauftrag anlegen.
SUCHLINKS_S197 = [
    "Für den Mustang S197 5.0 (selbst nachschauen / Suchauftrag anlegen)",
    ("🇩🇪", "mobile.de – Ford Mustang", "https://suchen.mobile.de/auto/ford-mustang.html", "s197"),
    ("🇺🇸", "cars.com – Mustang GT 2011–2014", "https://www.cars.com/shopping/results/?makes[]=ford&models[]=ford-mustang&year_min=2011&year_max=2014", "s197"),
    ("🇺🇸", "AutoTrader.com – Mustang 2011–2014", "https://www.autotrader.com/cars-for-sale/ford/mustang?startYear=2011&endYear=2014", "s197"),
    ("🇺🇸", "CarGurus – Mustang", "https://www.cargurus.com/Cars/l-Used-Ford-Mustang-d2", "s197"),
    ("🇺🇸", "AutoTempest – Mustang 2011–2014", "https://www.autotempest.com/results?make=ford&model=mustang&minyear=2011&maxyear=2014", "s197"),
    ("🇺🇸", "Cars & Bids – Mustang", "https://carsandbids.com/search?q=mustang", "s197"),
    ("🇨🇭", "AutoScout24.ch – Mustang", "https://www.autoscout24.ch/de/s/mo-mustang/mk-ford", "s197"),
    ("🌐", "Facebook Marketplace – Mustang GT", "https://www.facebook.com/marketplace/search/?query=mustang%20gt%205.0", "s197"),
    ("📊", "Bring a Trailer – verkaufte Mustang 2011–2014", "https://bringatrailer.com/ford/mustang/", "s197"),
    "Für den Mustang S550 V8 (selbst nachschauen / Suchauftrag anlegen)",
    ("🇩🇪", "mobile.de – Ford Mustang ab 2015", "https://suchen.mobile.de/auto/ford-mustang.html", "s550"),
    ("🇺🇸", "cars.com – Mustang GT 2015–2023", "https://www.cars.com/shopping/results/?makes[]=ford&models[]=ford-mustang&year_min=2015&year_max=2023", "s550"),
    ("🇺🇸", "AutoTempest – Mustang GT 2015–2023", "https://www.autotempest.com/results?make=ford&model=mustang&minyear=2015&maxyear=2023&trim_kw=gt", "s550"),
    ("🌐", "Facebook Marketplace – Mustang GT", "https://www.facebook.com/marketplace/search/?query=mustang%20gt%205.0", "s550"),
]
SUCHLINKS_AUDI = [
    "Für Audi S4 / S5 / S6 / S7 (selbst nachschauen / Suchauftrag anlegen)",
    ("🇩🇪", "mobile.de – Audi S4", "https://suchen.mobile.de/fahrzeuge/search.html?ms=1900%3B47%3B%3B&fr=2009%3A", "s4b8 s4b9"),
    ("🇩🇪", "mobile.de – Audi S5", "https://suchen.mobile.de/fahrzeuge/search.html?ms=1900%3B48%3B%3B&fr=2007%3A", "s5_8t s5b9"),
    ("🇩🇪", "mobile.de – Audi S6", "https://suchen.mobile.de/fahrzeuge/search.html?ms=1900%3B14%3B%3B&fr=2012%3A&frn=2018", "s6c7"),
    ("🇨🇭", "AutoScout24.ch – Audi S4", "https://www.autoscout24.ch/de/s/mo-s4/mk-audi", "s4b8 s4b9"),
    ("🇨🇭", "AutoScout24.ch – Audi S5", "https://www.autoscout24.ch/de/s/mo-s5/mk-audi", "s5_8t s5b9"),
    ("🇨🇭", "AutoScout24.ch – Audi S6", "https://www.autoscout24.ch/de/s/mo-s6/mk-audi", "s6c7"),
    ("🌐", "Facebook Marketplace – Audi S4", "https://www.facebook.com/marketplace/search/?query=audi%20s4", "s4b8 s4b9"),
    ("🇩🇪", "mobile.de – Audi S4 B5 (1997–2003)", "https://suchen.mobile.de/fahrzeuge/search.html?ms=1900%3B47%3B%3B&fr=1997%3A&frn=2003", "s4b5"),
    ("🌐", "Facebook Marketplace – Audi S4 B5", "https://www.facebook.com/marketplace/search/?query=audi%20s4%20b5", "s4b5"),
    ("🌐", "Facebook Marketplace – Audi S5", "https://www.facebook.com/marketplace/search/?query=audi%20s5", "s5_8t s5b9"),
    ("🌐", "Facebook Marketplace – Audi S6", "https://www.facebook.com/marketplace/search/?query=audi%20s6", "s6c7"),
    ("🇨🇭", "AutoScout24.ch – Audi S7", "https://www.autoscout24.ch/de/s/mo-s7/mk-audi", "s7c7"),
    ("🌐", "Facebook Marketplace – Audi S7", "https://www.facebook.com/marketplace/search/?query=audi%20s7", "s7c7"),
]
SUCHLINKS_BMW = [
    "Für den BMW 535i / 540i (selbst nachschauen / Suchauftrag anlegen)",
    ("🇩🇪", "mobile.de – BMW 535i (EZ ab 2013)", "https://suchen.mobile.de/fahrzeuge/search.html?ms=3500%3B36%3B%3B&fr=2013%3A&ft=PETROL", "bmw5f"),
    ("🇩🇪", "mobile.de – BMW 540i (EZ ab 2017)", "https://suchen.mobile.de/fahrzeuge/search.html?ms=3500%3B41%3B%3B&fr=2017%3A&ft=PETROL", "bmw5g"),
    ("🇨🇭", "AutoScout24.ch – BMW 535i", "https://www.autoscout24.ch/de/s/mo-535/mk-bmw", "bmw5f"),
    ("🇨🇭", "AutoScout24.ch – BMW 540i", "https://www.autoscout24.ch/de/s/mo-540/mk-bmw", "bmw5g"),
    ("🇫🇷", "Leboncoin – BMW 540i", "https://www.leboncoin.fr/recherche?category=2&text=bmw%20540i", "bmw5g"),
    ("🇮🇹", "Subito – BMW 540i", "https://www.subito.it/annunci-italia/vendita/auto/?q=bmw+540i", "bmw5g"),
    ("🌐", "Facebook Marketplace – BMW 535i", "https://www.facebook.com/marketplace/search/?query=bmw%20535i", "bmw5f"),
    ("🌐", "Facebook Marketplace – BMW 540i", "https://www.facebook.com/marketplace/search/?query=bmw%20540i", "bmw5g"),
    ("🇩🇪", "mobile.de – BMW 530d (F10/F11, 2010–2017)", "https://suchen.mobile.de/fahrzeuge/search.html?ms=3500%3B33%3B%3B&fr=2010%3A&frn=2017&ft=DIESEL", "bmw5d"),
    ("🇩🇪", "mobile.de – BMW 535d (F10/F11, 2010–2017)", "https://suchen.mobile.de/fahrzeuge/search.html?ms=3500%3B36%3B%3B&fr=2010%3A&frn=2017&ft=DIESEL", "bmw5d"),
    ("🌐", "Facebook Marketplace – BMW 535d / M550d", "https://www.facebook.com/marketplace/search/?query=bmw%20535d", "bmw5d"),
]

SUCHLINKS_C7 = [
    "Für die C7 Z06 (selbst nachschauen / Suchauftrag anlegen)",
    ("🇩🇪", "mobile.de – Corvette ab 2015, ab 440 kW", "https://suchen.mobile.de/fahrzeuge/search.html?ms=1700%3B6%3B%3B&fr=2015%3A&pw=440%3A&dam=false", "c7z06"),
    ("🇺🇸", "cars.com – Corvette Z06 2015–2019", "https://www.cars.com/shopping/results/?makes[]=chevrolet&models[]=chevrolet-corvette&trims[]=chevrolet-corvette-z06&year_min=2015&year_max=2019&stock_type=used", "c7z06"),
    ("🇺🇸", "AutoTrader.com – Corvette Z06", "https://www.autotrader.com/cars-for-sale/chevrolet/corvette/z06?startYear=2015&endYear=2019", "c7z06"),
    ("🇺🇸", "AutoTempest – Corvette Z06 2015–2019", "https://www.autotempest.com/results?make=chevrolet&model=corvette&trim_kw=z06&minyear=2015&maxyear=2019", "c7z06"),
    ("🇺🇸", "CorvetteForum – Marktplatz C7", "https://www.corvetteforum.com/forums/c7-corvettes-for-sale-48/", "c7z06"),
    ("📊", "Bring a Trailer – verkaufte C7 Z06", "https://bringatrailer.com/chevrolet/c7-corvette-z06/", "c7z06"),
    "Japan & weltweite Exportbörsen für die Z06 (Japan: Transport ca. 2.500–3.500 € bis Bremerhaven)",
    ("🇯🇵", "Goo-net (größte Börse Japans, japanisch)", "https://www.goo-net.com/", "c7z06"),
    ("🇯🇵", "CarSensor (japanisch)", "https://www.carsensor.net/usedcar/bCH/s010/index.html", "c7z06"),
    ("🇯🇵", "Yahoo! Auctions Japan (aus der EU gesperrt → über Buyee/ZenMarket)", "https://auctions.yahoo.co.jp/search/search?p=corvette", "c7z06"),
    ("🇯🇵", "Mercari Japan", "https://jp.mercari.com/search?keyword=corvette", "c7z06"),
    ("🇯🇵", "Goo-net Exchange (englisch, Export)", "https://www.goo-net-exchange.com/usedcars/CHEVROLET/CORVETTE/", "c7z06"),
    ("🇯🇵", "BE FORWARD (Export)", "https://www.beforward.jp/", "c7z06"),
    ("🇯🇵", "SBT Japan (Export)", "https://www.sbtjapan.com/used-cars/chevrolet/corvette", "c7z06"),
    ("🇯🇵", "TCV / tradecarview (Export)", "https://www.tc-v.com/used_car/chevrolet/corvette/", "c7z06"),
    ("🇯🇵", "Japan Car Direct (Export)", "https://www.japancardirect.com/", "c7z06"),
    ("🇯🇵", "Picknbuy24 (Export)", "https://www.picknbuy24.com/usedcar/?mk=CHEVROLET", "c7z06"),
    ("🇯🇵", "Buyee (bietet für dich bei Yahoo Auctions)", "https://buyee.jp/item/search/query/corvette", "c7z06"),
    ("🇯🇵", "ZenMarket (bietet für dich bei Yahoo Auctions)", "https://zenmarket.jp/en/yahoo.aspx?q=corvette", "c7z06"),
    ("🇯🇵", "FromJapan (bietet für dich bei Yahoo Auctions)", "https://www.fromjapan.co.jp/", "c7z06"),
    ("🇨🇦", "AutoTrader.ca (größte Börse Kanadas)", "https://www.autotrader.ca/cars/chevrolet/corvette/", "c7z06"),
    ("🇦🇺", "carsales.com.au (Australien)", "https://www.carsales.com.au/cars/chevrolet/corvette/", "c7z06"),
    ("🇳🇿", "Trade Me (Neuseeland)", "https://www.trademe.co.nz/a/motors/cars/chevrolet/corvette", "c7z06"),
    ("🇦🇪", "dubizzle (Dubai – viele US-Autos, oft Export)", "https://uae.dubizzle.com/motors/used-cars/chevrolet/corvette/", "c7z06"),
    ("🌐", "Classic Driver (Klassiker-Händler weltweit)", "https://www.classicdriver.com/en/cars", "c7z06"),
]

SUCHLINKS_C6 = [
    "Für die C6 (selbst nachschauen / Suchauftrag anlegen)",
    ("🇩🇪", "mobile.de – Corvette 2005–2013", "https://suchen.mobile.de/fahrzeuge/search.html?ms=1700%3B6%3B%3B&fr=2005%3A2013&dam=false", "c6"),
    ("🇺🇸", "cars.com – Corvette 2005–2013", "https://www.cars.com/shopping/results/?makes[]=chevrolet&models[]=chevrolet-corvette&year_min=2005&year_max=2013&stock_type=used", "c6"),
    ("🇺🇸", "AutoTrader.com – Corvette 2005–2013", "https://www.autotrader.com/cars-for-sale/chevrolet/corvette?startYear=2005&endYear=2013", "c6"),
    ("🇺🇸", "CarGurus – Corvette", "https://www.cargurus.com/Cars/l-Used-Chevrolet-Corvette-d22", "c6"),
    ("🇺🇸", "AutoTempest – Corvette 2005–2013 (viele Seiten auf einmal)", "https://www.autotempest.com/results?make=chevrolet&model=corvette&minyear=2005&maxyear=2013", "c6"),
    ("🇺🇸", "Cars & Bids – C6", "https://carsandbids.com/search?q=corvette%20c6", "c6"),
    ("🇺🇸", "Hemmings – Corvette", "https://www.hemmings.com/classifieds/cars-for-sale/chevrolet/corvette", "c6"),
    ("🇺🇸", "CorvetteForum – Marktplatz C6", "https://www.corvetteforum.com/forums/c6-corvettes-for-sale-wanted-174/", "c6"),
    ("🇩🇪", "eBay.de – Corvette C6", "https://www.ebay.de/sch/9801/i.html?_nkw=corvette+c6", "c6"),
    ("🇨🇭", "AutoScout24.ch – Corvette", "https://www.autoscout24.ch/de/s/mo-corvette/mk-chevrolet", "c6"),
    ("🇬🇧", "Car & Classic – C6", "https://www.carandclassic.com/search?q=corvette%20c6", "c6"),
    ("🌐", "Facebook Marketplace – Corvette C6", "https://www.facebook.com/marketplace/search/?query=corvette%20c6", "c6"),
    "Preisarchive C6: was eine C6 wirklich gebracht hat",
    ("📊", "Bring a Trailer – verkaufte C6", "https://bringatrailer.com/chevrolet/c6-corvette/", "c6"),
    ("📊", "bid.cars – C6 bei Copart/IAAI (mit Endpreisen)", "https://bid.cars/en/search/results?search-type=filters&type=Automobile&make=Chevrolet&model=Corvette&year-from=2005&year-to=2013", "c6"),
    ("📊", "Stat.vin – Corvette", "https://stat.vin/cars/chevrolet/corvette", "c6"),
]

SUCHLINKS = [
    "Inserate (sperren Programme – bitte selbst schauen)",
    ("🇺🇸", "Hemmings", "https://www.hemmings.com/classifieds/cars-for-sale/chevrolet/corvette"),
    ("🇬🇧", "Car & Classic", "https://www.carandclassic.com/search?q=corvette"),
    ("🇩🇪", "mobile.de", "https://suchen.mobile.de/auto/corvette.html"),
    ("🇩🇪", "eBay.de (Autos)", "https://www.ebay.de/sch/9801/i.html?_nkw=corvette+c5"),
    ("🇺🇸", "eBay Motors", "https://www.ebay.com/sch/6001/i.html?_nkw=corvette+c5"),
    ("🇨🇭", "AutoScout24.ch", "https://www.autoscout24.ch/de/s/mo-corvette/mk-chevrolet"),
    ("🇨🇭", "tutti.ch", "https://www.tutti.ch/de/q/suche?query=corvette"),
    ("🇫🇷", "leboncoin", "https://www.leboncoin.fr/recherche?category=2&text=corvette"),
    ("🇫🇷", "La Centrale", "https://www.lacentrale.fr/listing?makesModelsCommercialNames=CHEVROLET%3ACORVETTE"),
    ("🇮🇹", "Subito.it", "https://www.subito.it/annunci-italia/vendita/auto/?q=corvette"),
    ("🇫🇮", "Nettiauto", "https://www.nettiauto.com/chevrolet/corvette"),
    ("🇩🇰", "Bilbasen", "https://www.bilbasen.dk/brugt/bil/chevrolet/corvette"),
    ("🇬🇧", "Copart UK", "https://www.copart.co.uk/search/corvette"),
    ("🇩🇪", "Copart Deutschland", "https://www.copart.de/de/search/corvette"),
    ("🇺🇸", "Cars.com", "https://www.cars.com/shopping/results/?makes[]=chevrolet&models[]=chevrolet-corvette&year_min=1997&year_max=2004"),
    ("🇺🇸", "CarGurus", "https://www.cargurus.com/Cars/l-Used-Chevrolet-Corvette-d22"),
    ("🇺🇸", "Autotrader.com", "https://www.autotrader.com/cars-for-sale/chevrolet/corvette?startYear=1997&endYear=2004"),
    ("🇺🇸", "Cars & Bids", "https://carsandbids.com/search?q=corvette%20c5"),
    ("🇺🇸", "CorvetteForum (Marktplatz)", "https://www.corvetteforum.com/marketplace/"),
    ("🌐", "Facebook Marketplace", "https://www.facebook.com/marketplace/search/?query=corvette%20c5"),
    ("🇺🇸", "AutoTempest (Cars.com, Autotrader, eBay, CarGurus … auf einmal)", "https://www.autotempest.com/results?make=chevrolet&model=corvette&minyear=1997&maxyear=2004"),
    ("🇪🇺", "AutoUncle (Preisvergleich Europa)", "https://www.autouncle.de/de/gebrauchtwagen/Chevrolet/Corvette?s%5Bmin_year%5D=1997&s%5Bmax_year%5D=2004"),
    ("🇱🇻", "Auto24.lv", "https://www.auto24.lv/"),
    ("🇭🇷", "Njuškalo", "https://www.njuskalo.hr/rabljeni-auti/chevrolet-corvette"),
    ("🇸🇮", "Bolha", "https://www.bolha.com/avto-oglasi/chevrolet-corvette"),
    "Japan & weltweite Exportbörsen (Japan: Transport ca. 2.500–3.500 € bis Bremerhaven)",
    ("🇯🇵", "Goo-net (größte Börse Japans, japanisch)", "https://www.goo-net.com/"),
    ("🇯🇵", "CarSensor (japanisch)", "https://www.carsensor.net/usedcar/bCH/s010/index.html"),
    ("🇯🇵", "Yahoo! Auctions Japan (aus der EU gesperrt → über Buyee/ZenMarket)", "https://auctions.yahoo.co.jp/search/search?p=corvette"),
    ("🇯🇵", "Mercari Japan", "https://jp.mercari.com/search?keyword=corvette"),
    ("🇯🇵", "Goo-net Exchange (englisch, Export)", "https://www.goo-net-exchange.com/usedcars/CHEVROLET/CORVETTE/"),
    ("🇯🇵", "BE FORWARD (Export)", "https://www.beforward.jp/"),
    ("🇯🇵", "SBT Japan (Export)", "https://www.sbtjapan.com/used-cars/chevrolet/corvette"),
    ("🇯🇵", "TCV / tradecarview (Export)", "https://www.tc-v.com/used_car/chevrolet/corvette/"),
    ("🇯🇵", "Japan Car Direct (Export)", "https://www.japancardirect.com/"),
    ("🇯🇵", "Picknbuy24 (Export)", "https://www.picknbuy24.com/usedcar/?mk=CHEVROLET"),
    ("🇯🇵", "Buyee (bietet für dich bei Yahoo Auctions)", "https://buyee.jp/item/search/query/corvette"),
    ("🇯🇵", "ZenMarket (bietet für dich bei Yahoo Auctions)", "https://zenmarket.jp/en/yahoo.aspx?q=corvette"),
    ("🇯🇵", "FromJapan (bietet für dich bei Yahoo Auctions)", "https://www.fromjapan.co.jp/"),
    ("🇨🇦", "AutoTrader.ca (größte Börse Kanadas)", "https://www.autotrader.ca/cars/chevrolet/corvette/"),
    ("🇦🇺", "carsales.com.au (Australien)", "https://www.carsales.com.au/cars/chevrolet/corvette/"),
    ("🇳🇿", "Trade Me (Neuseeland)", "https://www.trademe.co.nz/a/motors/cars/chevrolet/corvette"),
    ("🇦🇪", "dubizzle (Dubai – viele US-Autos, oft Export)", "https://uae.dubizzle.com/motors/used-cars/chevrolet/corvette/"),
    ("🌐", "Classic Driver (Klassiker-Händler weltweit)", "https://www.classicdriver.com/en/cars"),
    "Auktionen (nicht automatisch lesbar)",
    ("🇸🇪", "Klaravik", "https://www.klaravik.se/auktion/"),
    ("🇩🇰", "Bruun Rasmussen (Klassiker)", "https://bruunrasmussen.dk/"),
    ("🇺🇸", "Mecum", "https://www.mecum.com/"),
    ("🇺🇸", "Barrett-Jackson", "https://www.barrett-jackson.com/"),
    ("🇨🇦", "IAAI Kanada", "https://ca.iaai.com/Search?Keyword=corvette"),
    ("🇨🇦", "Impact Auto Auctions", "https://www.impactauto.ca/"),
    ("🇪🇸", "Copart Spanien", "https://www.copart.es/search/corvette"),
    ("🇬🇧", "SYNETIQ (Unfallwagen)", "https://www.synetiq.co.uk/"),
    ("🇬🇧", "Collecting Cars", "https://collectingcars.com/"),
    ("🌐", "Catawiki (Autos)", "https://www.catawiki.com/en/s?q=corvette"),
    ("🇧🇪", "Vavato", "https://www.vavato.com/en/search?q=corvette"),
    ("🇳🇱", "Troostwijk", "https://www.troostwijkauctions.com/en/search?q=corvette"),
    ("🇺🇸", "Salvage Reseller", "https://www.salvagereseller.com/cars-for-sale/make/chevrolet/model/corvette"),
    ("🇺🇸", "SCA Auctions", "https://sca.auction/en/search?q=corvette"),
    "Makler: Copart/IAAI-Autos als Privatperson ersteigern (gleiche Autos wie oben)",
    ("🇺🇸", "AutoBidMaster", "https://www.autobidmaster.com/en/search/?q=corvette"),
    ("🇺🇸", "A Better Bid", "https://www.abetterbid.com/"),
    ("🇺🇸", "SalvageBid", "https://www.salvagebid.com/"),
    "Preisarchive: was eine C5 bei Auktionen wirklich gebracht hat",
    ("📊", "bid.cars (Copart + IAAI, mit Endpreisen)", "https://bid.cars/en/search/results?search-type=filters&type=Automobile&make=Chevrolet&model=Corvette&year-from=1997&year-to=2004"),
    ("📊", "Stat.vin", "https://stat.vin/cars/chevrolet/corvette"),
    ("📊", "AutoAstat", "https://autoastat.com/en/chevrolet/corvette"),
    ("📊", "Bring a Trailer – verkaufte C5", "https://bringatrailer.com/chevrolet/c5-corvette/"),
]


def _vin(v) -> str:
    v = (v or "").strip().upper()
    return v if re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", v) else ""


# Eindeutig: Umbauten mit anderem Aussehen (Text und Titel)
_UMBAU_TEXT = re.compile(
    r"(?i)\baat\b|advanced automotive tech|(?:body|c1|1953|'53|retro|roadster|speedster)[- ]conversion|"
    r"c1[- ]inspired|1953[- ](?:style|look|body)|(?:1953|'53|c1) tribute|specter werkes|callaway c12|kit ?car|"
    r"(?<!pace car )\breplica\b(?! (?:z06 )?(?:wheels|rims|felgen|räder|seats))|replika|"
    r"not street legal|track[- ]only|keine stra(?:ss|ß)enzulassung")
# Nur im Titel aussagekräftig (im Text oft Händler-Werbung: "Spezialist für Rennwagen")
_UMBAU_TITEL = re.compile(r"(?i)\brace ?car\b|rennwagen|rennfahrzeug|\bgt1\b|\btribute\b|nachbau")
# Bei der C5 ein Karosserie-Umbau – bei der Z06 dagegen Serie
_UMBAU_C5 = re.compile(r"(?i)wide ?body|breitbau")


def umbau(titel: str, text: str, profil: str = "c5") -> str:
    """Kurzer Grund, wenn das Auto zwar eine C5/C7 als Basis hat, aber ganz anders aussieht
    (Retro-Umbau im Stil von 1953, Rennwagen, Karosserie-Umbau). Sonst ""."""
    alles = f"{titel}\n{(text or '')[:2500]}"
    m = _UMBAU_TEXT.search(alles) or _UMBAU_TITEL.search(titel) or (
        _UMBAU_C5.search(alles) if profil == "c5" else None)
    return m.group(0) if m else ""


def _ort(a: dict) -> str:
    """'Rogers, MN' und 'Rogers, Minnesota' und 'Lexington (South Carolina)' -> 'rogers'."""
    return re.split(r"[,(]", (a.get("o") or "").lower())[0].strip()


def gruppen_bilden(autos: list[dict]) -> None:
    """Findet dasselbe Auto auf mehreren Seiten und gibt allen die gleiche Gruppe "gr".

    Sicher:     gleiche vollständige Fahrgestellnummer (VIN).
    Vermutlich: andere Seite, gleiches Baujahr, fast gleicher km-Stand (keine runde
                Zahl wie 100.000) und ähnlicher Preis (höchstens 25 % Unterschied).
    """
    eltern = list(range(len(autos)))

    def wurzel(i):
        while eltern[i] != i:
            eltern[i] = eltern[eltern[i]]
            i = eltern[i]
        return i

    sicher = set()

    def verbinden(i, j, ist_sicher):
        a, b = wurzel(i), wurzel(j)
        if a != b:
            eltern[b] = a
        if ist_sicher:
            sicher.add(i), sicher.add(j)

    nach_vin = {}
    for i, a in enumerate(autos):
        if _vin(a["vin"]):
            if _vin(a["vin"]) in nach_vin:
                verbinden(nach_vin[_vin(a["vin"])], i, True)
            else:
                nach_vin[_vin(a["vin"])] = i

    kandidaten = sorted((i for i, a in enumerate(autos)
                         if a["j"] and a["km"] and a["km"] >= 1000 and a["km"] % 1000),
                        key=lambda i: (autos[i]["j"], autos[i]["km"]))
    for pos, i in enumerate(kandidaten):
        a = autos[i]
        for j in kandidaten[pos + 1:]:
            b = autos[j]
            if b["j"] != a["j"] or b["km"] - a["km"] > max(5, a["km"] * 0.0002):
                break
            if a["qk"] == b["qk"]:
                continue
            if a["e"] and b["e"] and abs(a["e"] - b["e"]) > 0.25 * max(a["e"], b["e"]):
                continue
            verbinden(i, j, False)

    # Gleicher Händler stellt dasselbe Auto mehrfach ein (oft auf USCar-Trader UND ClassicCars):
    # gleiche Suche, gleiches Baujahr, gleicher Preis (±0,5 %), gleicher Ort
    def verschieden(a, b):
        va, vb = _vin(a["vin"]), _vin(b["vin"])
        if va and vb and va != vb:
            return True
        if a["km"] and b["km"] and abs(a["km"] - b["km"]) > 0.05 * max(a["km"], b["km"]) + 50:
            return True
        return False

    nach_preis = {}
    for i, a in enumerate(autos):
        if a["e"] and a["e"] >= 3000 and a["j"] and _ort(a):
            nach_preis.setdefault((a.get("pr"), a["j"], a["la"], _ort(a)), []).append(i)
    # Manche Händler verlangen für viele Autos exakt denselben Preis -> dort reicht der Preis nicht
    preis_am_ort = {}
    for a in autos:
        if a["e"] and _ort(a):
            schl = (a["la"], _ort(a), round(a["e"] / 100))
            preis_am_ort[schl] = preis_am_ort.get(schl, 0) + 1
    for liste in nach_preis.values():
        liste.sort(key=lambda i: autos[i]["e"])
        for pos, i in enumerate(liste):
            for j in liste[pos + 1:]:
                a, b = autos[i], autos[j]
                if b["e"] - a["e"] > 0.005 * b["e"]:
                    break
                if verschieden(a, b):
                    continue
                einheitspreis = preis_am_ort.get((a["la"], _ort(a), round(a["e"] / 100)), 0) >= 4
                if einheitspreis and not (a["km"] and b["km"] and abs(a["km"] - b["km"]) <= 0.002 * a["km"] + 20):
                    continue
                verbinden(i, j, False)

    # Europa: km oft gerundet (45.000) – gleiches Baujahr, exakt gleicher km-Stand, gleiches Land,
    # Preis höchstens 10 % auseinander, auf verschiedenen Seiten oder im selben Ort
    # Ist der km-Stand "krumm" (26.232) und der Preis fast gleich, darf das Baujahr um 1 abweichen:
    # die eine Seite nennt das Modelljahr, die andere die Erstzulassung.
    nach_km = {}
    for i, a in enumerate(autos):
        if a["j"] and a["km"] and a["km"] >= 5000 and a["e"]:
            nach_km.setdefault((a.get("pr"), a["km"], a["la"]), []).append(i)
    for liste in nach_km.values():
        for pos, i in enumerate(liste):
            for j in liste[pos + 1:]:
                a, b = autos[i], autos[j]
                if abs(a["j"] - b["j"]) > 1 or verschieden(a, b):
                    continue
                if a["j"] != b["j"] and (a["km"] % 1000 == 0 or abs(a["e"] - b["e"]) > 0.03 * max(a["e"], b["e"])):
                    continue
                if abs(a["e"] - b["e"]) > 0.10 * max(a["e"], b["e"]):
                    continue
                if a["qk"] != b["qk"] or (_ort(a) and _ort(a) == _ort(b)):
                    verbinden(i, j, False)

    for i, a in enumerate(autos):
        a["gr"] = wurzel(i)
    groesse = {}
    for a in autos:
        groesse[a["gr"]] = groesse.get(a["gr"], 0) + 1
    for i, a in enumerate(autos):
        a["gs"] = groesse[a["gr"]] > 1 and i in sicher


def wieder_eingestellt(autos: list[dict]) -> None:
    """Findet Autos, die offline gingen und später als NEUES Inserat wieder auftauchten
    (z. B. vom Verkäufer gelöscht und neu eingestellt, oft mit anderem Preis).

    Sicher:     gleiche vollständige VIN.
    Vermutlich: gleiche Suche, gleiches Baujahr, gleiches Land, km gleich oder etwas höher
                (höchstens +3.000, keine runde Zahl), gleiche Farbe und gleicher Ort/Seite/Verkäufer.
    Ergebnis: neu["wd"] = Angaben zum alten Inserat, alt["wn"] = Schlüssel des neuen.
    """
    weg = [a for a in autos if not a["on"] and a.get("off")]
    online = [a for a in autos if a["on"]]
    for alt in weg:
        va = _vin(alt["vin"])
        bester, bester_abstand, sicher = None, None, False
        for n in online:
            # erst NACHDEM das alte verschwand gefunden – sonst ist es nur dasselbe Auto auf zwei Seiten
            if n["pr"] != alt["pr"] or n["k"] == alt["k"] or (n["gef"] or "") < (alt["off"] or ""):
                continue
            if va and _vin(n["vin"]) == va:
                bester, bester_abstand, sicher = n, -1, True
                break
            if not (n["j"] and n["j"] == alt["j"] and n["la"] == alt["la"] and n["km"] and alt["km"]
                    and alt["km"] >= 1000):
                continue
            mehr = n["km"] - alt["km"]
            if not (0 <= mehr <= 3000) or (alt["km"] % 1000 == 0 and mehr != 0):
                continue
            if alt.get("fa") and n.get("fa") and alt["fa"] != n["fa"]:
                continue
            if not ((_ort(alt) and _ort(alt) == _ort(n)) or alt["qk"] == n["qk"] or (alt["v"] and alt["v"] == n["v"])):
                continue
            if alt["e"] and n["e"] and abs(alt["e"] - n["e"]) > 0.4 * max(alt["e"], n["e"]):
                continue
            if bester_abstand is None or mehr < bester_abstand:
                bester, bester_abstand = n, mehr
        if bester is None:
            continue
        frueher = bester.get("wd")
        if frueher and (frueher["off"] or "") > (alt["off"] or ""):
            continue  # es gibt ein noch jüngeres altes Inserat
        bester["wd"] = {"k": alt["k"], "p": alt["p"], "w": alt["w"], "e": alt["e"], "q": alt["q"],
                        "l": alt["l"], "gef": alt["gef"], "off": alt["off"], "km": alt["km"], "s": sicher}
        alt["wn"] = bester["k"]


# Unter diesen Preisen ist es kein echter Preis, sondern ein Platzhalter (1 €, 100 €, 999 € …)
PLATZHALTER_UNTER = {"c5": 3000, "c6": 6000, "c7z06": 15000, "s197": 5000, "bmw5f": 3000, "bmw5g": 8000, "s6c7": 5000, "s7c7": 6000, "s4b8": 3000, "s4b9": 10000, "s5_8t": 3000, "s5b9": 10000, "s550": 12000, "bmw5d": 4000, "s4b5": 2500}


def _fantasiepreis(p) -> bool:
    """99.999, 111.111, 123.456, 999.999 … – solche Preise sind Platzhalter, kein echter Preis."""
    try:
        s = str(int(float(p)))
    except (TypeError, ValueError):
        return False
    return len(s) >= 5 and (len(set(s)) == 1 or s in "1234567890" or s in "9876543210")


def platzhalter_preise(autos: list[dict]) -> None:
    """Preise wie 1 € sind Platzhalter: wie „Preis auf Anfrage“ behandeln (kein Schnäppchen, kein Marktvergleich).
    Auktionen ausgenommen – dort ist ein niedriges Startgebot normal."""
    for a in autos:
        if a["ak"] == "Auktion" or not a["e"]:
            continue
        if a["e"] < PLATZHALTER_UNTER.get(a.get("pr"), 3000) or _fantasiepreis(a["p"]):
            a["ph"], a["p"], a["e"], a["imp"] = a["p"], None, None, None


def _text_schluessel(text: str) -> str:
    t = re.sub(r"[^a-z0-9]", "", (text or "").lower())
    return t[:400] if len(t) >= 250 else ""


def echtheit(autos: list[dict], foto_hash: dict) -> None:
    """Echtheits-Check: Taucht dasselbe Foto, derselbe Beschreibungstext oder dieselbe VIN bei einem
    ANDEREN Verkäufer an einem ANDEREN Ort auf? Das kann ein Importhändler sein, der ein US-Auto
    weiterverkauft – oder ein Betrüger mit kopierten Fotos. Ergebnis: a["ec"] = Liste der Treffer."""
    def verk(a):
        return re.sub(r"[^a-z0-9]", "", (a.get("v") or "").lower())[:20]

    index = {}
    for a in autos:
        if not a["on"] and (a.get("off") or "") < (datetime.now() - timedelta(days=120)).isoformat():
            continue
        schl = []
        h = foto_hash.get(a["k"])
        if h:
            schl.append(("foto", h))
        ts = _text_schluessel(a.get("b"))
        if ts:
            schl.append(("text", ts))
        if _vin(a["vin"]):
            schl.append(("vin", _vin(a["vin"])))
        for s in schl:
            index.setdefault(s, []).append(a)
    for (art, _), liste in index.items():
        # Platzhalterbilder / Plattform-Standardtexte tauchen bei vielen auf -> nicht aussagekräftig
        if len(liste) < 2 or (art != "vin" and len(liste) > 4):
            continue
        for a in liste:
            if not a["on"]:
                continue
            for b in liste:
                if b is a or (verk(a) and verk(a) == verk(b)) or (_ort(a) and _ort(a) == _ort(b)) \
                        or (a["qk"] == b["qk"] and not verk(a)):
                    continue
                treffer = a.setdefault("ec", [])
                alt = next((x for x in treffer if x["k"] == b["k"]), None)
                grund = {"foto": "gleiches Foto", "text": "gleicher Text", "vin": "gleiche VIN"}[art]
                if alt:
                    if grund not in alt["g"]:
                        alt["g"].append(grund)
                    continue
                if len(treffer) < 4:
                    treffer.append({"k": b["k"], "g": [grund], "q": b["q"], "o": b["o"] or "", "la": b["la"],
                                    "v": b["v"] or "", "p": b["p"], "w": b["w"], "e": b["e"], "on": b["on"], "l": b["l"]})


SCHWERE = {"Totalschaden / Salvage": 0, "Unfall / Schaden": 1, "Defekt / Bastlerfahrzeug": 2,
           "Gebraucht": 3, "Gebraucht – Clean Title": 4}


def _app_dateien(ordner: Path) -> None:
    """Macht die Seite installierbar wie eine App (Startbildschirm, Vollbild) und zeigt
    ohne Netz die zuletzt geladenen Daten. Neue Daten haben immer Vorrang (erst Netz, dann Speicher)."""
    (ordner / "manifest.json").write_text(json.dumps({
        "name": "Carpark Autosuche", "short_name": "Autosuche", "start_url": "./", "scope": "./", "id": "./",
        "display": "standalone", "background_color": "#111827", "theme_color": "#111827",
        "description": "Corvette, Mustang, BMW und Audi – alle Angebote aus vielen Ländern",
        "icons": [{"src": "icon.png", "sizes": "180x180", "type": "image/png"},
                  {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}, ensure_ascii=False), encoding="utf-8")
    (ordner / "sw.js").write_text("""// Corvette-Suche: erst aus dem Netz laden, ohne Netz die zuletzt gespeicherte Version zeigen
const SPEICHER = "corvette-v1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  const schluessel = u.origin + u.pathname;          // ohne ?v=… – sonst wächst der Speicher bei jeder Version
  e.respondWith(fetch(e.request).then(antwort => {
    if (antwort.ok) { const kopie = antwort.clone(); caches.open(SPEICHER).then(c => c.put(schluessel, kopie)); }
    return antwort;
  }).catch(() => caches.match(schluessel)));
});
""", encoding="utf-8")


def _app_symbol(datei: Path, n: int = 180):
    """App-Symbol (n×n) für den Startbildschirm: rote Rennflagge auf Dunkel. Die Flagge liegt mittig
    in der sicheren Zone, damit Android das Symbol rund oder eckig zuschneiden kann."""
    if datei.exists():
        return
    import struct
    import zlib
    f = n / 180
    zeilen = bytearray()
    for y in range(n):
        zeilen.append(0)
        for x in range(n):
            farbe = (17, 24, 39)
            if 40 * f <= x < 140 * f and 45 * f <= y < 135 * f:
                feld = (int((x - 40 * f) // (20 * f)) + int((y - 45 * f) // (18 * f))) % 2
                farbe = (220, 38, 38) if feld else (255, 255, 255)
            zeilen += bytes(farbe)

    def block(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
           + block(b"IDAT", zlib.compress(bytes(zeilen), 9)) + block(b"IEND", b""))
    datei.write_bytes(png)


def utc(zeit):
    """Zeiten aus der Cloud (GitHub-Rechner laufen in UTC) als UTC kennzeichnen."""
    return zeit + "Z" if E.CLOUD and zeit and len(zeit) == 19 else zeit


def _waechter_bericht(db) -> dict:
    try:
        from . import waechter
        return waechter.bericht(db)
    except Exception:  # noqa: BLE001
        return {}


def _z06_pruefen(z, text: str) -> str:
    """C5/C6: früher reichte „Z06“ irgendwo im Text (z. B. „Z06-Felgen“) für die Variante Z06 – hier nachkorrigieren."""
    va = z["variante"] or ""
    if z["profil"] in ("c5", "c6") and "Z06" in va:
        from .seiten.baukasten import variante
        return variante(f"{z['titel'] or ''} {text or ''}", titel=z["titel"] or "")
    return va


def _jahr_ersatz(z, text: str):
    """Baujahr, wenn die Seite keins liefert: aus der Erstzulassung, sonst aus Titel/Inseratstext."""
    p = profile.PROFILE.get(z["profil"] or "c5")
    von, bis = (min(p.modelljahre) - 1, max(p.modelljahre) + 1) if p and p.modelljahre else (1990, 2030)
    m = re.search(r"((?:19|20)\d\d)", z["erstzulassung"] or "")
    if m and von <= int(m.group(1)) <= bis + 1:
        return int(m.group(1))
    j = inserat_text.jahr_aus_text(f"{z['titel']}\n{text}", von, bis)
    if j:
        return j
    m = re.match(r"\s*((?:19|20)\d\d)\b", z["titel"] or "")   # "2011 Ford Mustang GT"
    return int(m.group(1)) if m and von <= int(m.group(1)) <= bis else None


def mobilede_seite(ordner) -> None:
    """mobilede.html: Anleitung + Lesezeichen „📥 Zu Carpark“ für den mobile.de-Import aus der eigenen Browser-Sitzung."""
    import os
    import urllib.parse
    from pathlib import Path
    code = (Path(__file__).parent / "lesezeichen.js").read_text(encoding="utf-8")
    code = "\n".join(z for z in code.splitlines() if not z.strip().startswith("//"))
    code = re.sub(r"\s*\n\s*", " ", code).strip()
    code = code.replace("__REPO__", os.environ.get("GITHUB_REPOSITORY") or "carparkvette/carparkvette.github.io")
    link = "javascript:" + urllib.parse.quote(code, safe="(){};,=+'!*/:.?&[]<>|")
    seite = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>mobile.de → Carpark</title><style>
body{{font-family:system-ui,-apple-system,sans-serif;max-width:720px;margin:0 auto;padding:20px;line-height:1.55;color:#0f172a;background:#f8fafc}}
h1{{font-size:1.5rem}} .knopf{{display:inline-block;background:linear-gradient(135deg,#2563eb,#7c3aed);color:#fff;padding:14px 22px;border-radius:14px;
font-weight:700;text-decoration:none;font-size:1.1rem;box-shadow:0 8px 20px rgba(37,99,235,.3)}} ol li{{margin:8px 0}}
textarea{{width:100%;height:90px;font-size:.75rem;border-radius:10px;border:1px solid #cbd5e1;padding:8px}}
.box{{background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:14px 18px;margin:16px 0}} button{{padding:10px 16px;border-radius:10px;border:0;background:#0f172a;color:#fff;font-weight:600}}
small{{color:#64748b}}</style></head><body>
<p><a href="index.html">← zurück zur Übersicht</a></p>
<h1>📥 mobile.de-Autos zu Carpark holen</h1>
<p>mobile.de erlaubt Programmen keinen Zugriff (Sperre + robots.txt), und die offizielle Schnittstelle gibt es nur mit Händler-/API-Konto.
Erlaubt ist aber, dass <b>du selbst</b> mobile.de ansiehst und die angezeigten Autos mit einem Lesezeichen übernimmst.
Die Cloud erkennt, bewertet und übersetzt sie dann wie alle anderen.</p>
<div class="box"><b>Am PC:</b> Diesen Knopf in die Lesezeichenleiste ziehen:<br><br>
<a class="knopf" href="{html_lib.escape(link)}">📥 Zu Carpark</a></div>
<div class="box"><b>Am iPhone/Android:</b>
<ol><li>Diese Seite als Lesezeichen speichern (Teilen → Lesezeichen), Name: <b>Zu Carpark</b>.</li>
<li>Den Code unten kopieren: <button onclick="navigator.clipboard.writeText(document.getElementById('c').value);this.textContent='✔ kopiert'">Code kopieren</button></li>
<li>Lesezeichen bearbeiten und die Adresse durch den kopierten Code ersetzen.</li></ol>
<textarea id="c" readonly>{html_lib.escape(link)}</textarea></div>
<div class="box"><b>So benutzt du es:</b><ol>
<li>mobile.de öffnen, deine Suche aufrufen (z. B. Corvette C5, BMW 540i, Audi S4 …) – gern nach „Neueste zuerst“ sortiert.</li>
<li>Lesezeichen <b>Zu Carpark</b> antippen → GitHub öffnet sich mit fertigem Text → <b>„Submit new issue“</b> tippen.</li>
<li>Fertig. Beim nächsten Cloud-Lauf (spätestens ~30 Min.) sind die Autos auf der Seite. Das geht auch auf einer einzelnen Anzeige.</li></ol>
<small>Es wird nur gelesen, was du gerade siehst. Autos, die 21 Tage lang nicht erneut übernommen werden, gelten als offline.
Du musst bei GitHub angemeldet sein (gleiches Konto wie das Projekt).</small></div>
</body></html>"""
    (Path(ordner) / "mobilede.html").write_text(seite, encoding="utf-8")


def _hero_bilder():
    """Hintergrundbilder je Reiter (bilder/hero.json: {profil: {datei, autor, lizenz, seite, pos}})."""
    datei = Path(__file__).resolve().parent.parent / "bilder" / "hero.json"
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        daten = {}
    return json.dumps(daten, ensure_ascii=False).replace("</", "<\\/")


def _deutsch(ue) -> str:
    """Deutsche Übersetzung eines Inserats (oder '')."""
    try:
        return f"{ue[1] or ''}\n" + "\n".join(ue[2] or []) if ue and ue[0] not in ("de", "?") else ""
    except Exception:  # noqa: BLE001
        return ""


def erzeugen(db) -> str:
    zeilen, verlauf = datenbank.alle(db)
    pausen = datenbank.pausen(db)
    foto_ok = fotocheck.pruefen(db, zeilen)
    vins, rueckrufe = vin.alle(db)
    texte = inserat_text.alle(db)
    uebers = uebersetzen.alle(db)
    km_extra = inserat_text.km_alle(db)
    ki_bilder = bildki.alle(db)
    ki_farben = bildki.farben(db)
    autos = []
    for z in zeilen:
        volltext, liste = texte.get(z["schluessel"], ("", []))
        if not inserat_text.passt_zu(volltext, z["beschreibung"] or "", z["quelle"]):
            volltext, liste = "", []   # Text gehört zu einer anderen Anzeige -> lieber nichts als Falsches
        text = volltext if len(volltext) > len(z["beschreibung"] or "") else (z["beschreibung"] or "")
        zustand, zustand_grund = z["zustand"], z["zustand_details"]
        if volltext:
            # Der volle Inseratstext verrät manchmal einen Schaden, der in der Suche nicht stand
            z2, g2 = bestimme_zustand(f"{z['titel']}\n{volltext}", None, "")
            if SCHWERE.get(z2, 9) < SCHWERE.get(zustand, 9):
                zustand, zustand_grund = z2, g2 + " (aus dem Inseratstext)"
        p = profile.PROFILE.get(z["profil"] or "c5")
        if p and zustand in p.ohne_zustaende:
            continue  # z. B. Totalschaden bei der Z06-Suche
        fotos = json.loads(z["fotos"] or "[]")
        lokal = ""
        if z["foto_lokal"] and (FOTO_ORDNER / z["foto_lokal"]).exists():
            lokal = (FOTO_ORDNER / z["foto_lokal"]).relative_to(PROJEKT_ORDNER).as_posix()
        autos.append({
            "k": z["schluessel"], "t": z["titel"], "l": z["link"], "hl": z["haendler_link"],
            "j": z["baujahr"] or _jahr_ersatz(z, text), "jq": not z["baujahr"] and bool(_jahr_ersatz(z, text)),
            "p": z["preis"], "w": z["waehrung"], "e": z["preis_eur"],
            "km": z["km"] if z["km"] is not None else (km_extra.get(z["schluessel"]) or inserat_text.km_aus_text(f"{z['titel']}\n{text}")),
            "kq": z["km"] is None and bool(km_extra.get(z["schluessel"]) or inserat_text.km_aus_text(f"{z['titel']}\n{text}")), "la": z["land"] or "?", "o": z["standort"], "v": z["verkaeufer"],
            "z": zustand, "zd": zustand_grund, "vin": z["vin"], "va": bildki.variante_anpassen(_z06_pruefen(z, text), p.familie if p else "", f"{z['titel']} {text}", ki_bilder.get(z["schluessel"])),
            "f": z["farbe"], "g": z["getriebe"], "b": text[:3000] if z["online"] else text[:400],
            # aus dem Inseratstext erkannt: Ausstattung, Mängel, Reparaturen, Umbauten, Pluspunkte
            "mk": merkmale.analysieren(text, liste, z["titel"]) if z["online"] else {},
            "al": liste[:80] if z["online"] else [],
            "tx": z["schluessel"] in texte or z["quelle"] in inserat_text.NICHT_HOLEN,
            # "-" = Download fehlgeschlagen (Bildserver nicht erreichbar) -> gleich Hinweis statt leerem Warten
            "img": lokal or ("" if z["foto_lokal"] == "-" else (fotos[0] if fotos else "")), "fo": fotos[:40],
            "fx": z["foto_lokal"] == "-" and bool(fotos),
            "fk": (not fotos or foto_ok.get(z["schluessel"]) is False) and not lokal,
            "q": QUELLEN_NAMEN.get(z["quelle"], z["quelle"]), "qk": z["quelle"],
            "gef": utc(z["gefunden_am"]), "zg": utc(z["zuletzt_gesehen"]), "on": bool(z["online"]),
            "off": utc(z["offline_seit"]), "pv": verlauf.get(z["schluessel"], []),
            "ub": [[utc(w), utc(d)] for w, d in pausen.get(z["schluessel"], [])],
            "ez": z["erstzulassung"] or "", "c5": z["c5_sicherheit"] or "sicher",
            "c5g": z["c5_grund"] or "", "art": z["art"] or "", "ae": z["auktion_ende"] or "", "os": z["online_seit"] or "", "ps": z["ps"],
            "d": luftlinie_km(z["lat"], z["lon"]),
            "ko": [round(z["lat"], 3), round(z["lon"], 3)] if z["lat"] is not None and z["lon"] is not None else None,
            "fa": ausstattung.farbe(z["farbe"], z["titel"], text, _deutsch(uebers.get(z["schluessel"]))) or ki_farben.get(z["schluessel"], ""),
            # fq = Farbe nur vom Foto geschätzt (KI), nicht aus dem Inserat
            "fq": not ausstattung.farbe(z["farbe"], z["titel"], text, _deutsch(uebers.get(z["schluessel"]))) and bool(ki_farben.get(z["schluessel"])),
            "ge": ausstattung.getriebe(z["getriebe"], z["titel"], text, z["variante"]),
            "au": ausstattung.ausstattung(z["titel"], text, z["profil"] or "c5", liste, _deutsch(uebers.get(z["schluessel"]))),
            # weiß man genug über das Auto, um "hat X nicht" zu sagen? (Beschreibung oder Ausstattungsliste vorhanden)
            "ai": len(text) >= 250 or len(liste) >= 5,
            "ak": ausstattung.angebotsart(z["art"]),
            "um": umbau(z["titel"] or "", text, z["profil"] or "c5"),
            "imp": bewertung.import_kosten(z["land"], z["preis_eur"], z["quelle"], z["baujahr"]),
            "vc": vin.pruefen(_vin(z["vin"]), vins.get(_vin(z["vin"])), z["baujahr"], z["profil"] or "c5"),
            "pr": z["profil"] or "c5",
        })
        a = autos[-1]
        ue = uebers.get(z["schluessel"])
        if z["online"] and ue and ue[0] not in ("de", "?") and uebersetzen.passend(ue, text, liste):
            # deutsche Übersetzung (Original bleibt per Klick sichtbar)
            if ue[1]:
                a["bu"] = ue[1][:3000]
            if ue[2]:
                a["alu"] = ue[2][:80]
            a["bsp"] = uebersetzen.NAMEN.get(ue[0], ue[0])
        if a["pr"] == "s197" and "GT500" in (a["va"] or ""):
            a["au"] = [x for x in a["au"] if x != "Kompressor/Turbo"]   # beim GT500 ab Werk – kein Umbau
        if a["pr"] == "c7z06":
            # Z06-Ausstattung: Paket (aus VIN oder Inserat), Z07, Keramik, Comp-Sitze …
            trim = (vins.get(_vin(z["vin"])) or {}).get("Trim", "")
            zx = ausstattung_c7.erkennen(" | ".join([z["titel"] or "", text, " | ".join(liste)]), trim, z["getriebe"] or "")
            a["zx"] = {k: zx[k] for k in ("pk", "pq", "pt", "gt") if k in zx}
            a["au"] = [n.replace(" (im Z07 enthalten)", "") for n in zx["liste"]]
            if zx.get("gt"):
                a["ge"] = zx["gt"]
    for a in autos:
        a["dp"] = bewertung.vergleichspreis(a)
    platzhalter_preise(autos)
    gruppen_bilden(autos)   # vor der Preis-Ampel: dasselbe Auto auf mehreren Seiten zählt nur einmal
    bewertung.schnaeppchen_bewerten(autos)
    markt = {p.id: bewertung.markt_statistik([a for a in autos if a["pr"] == p.id], p.modelljahre)
             for p in profile.aktive()}
    profil_namen = {p.id: p.name for p in profile.aktive()}
    wieder_eingestellt(autos)
    echtheit(autos, fotocheck.fingerabdruecke(db))
    for a in autos:
        del a["qk"]
        if not a["ub"]:
            del a["ub"]
    anzahl = {p.id: sum(1 for a in autos if a["pr"] == p.id and a["on"]) for p in profile.aktive()}
    version = datetime.now().strftime("%Y%m%d%H%M")
    if E.CLOUD:
        # Jeder Reiter bekommt seine eigene Datendatei – das Handy lädt nur die, die gerade angezeigt wird
        # Schnell sichtbar: die Hauptdatei hat je Auto nur das erste Foto und eine kurze Beschreibung;
        # alle Fotos und der ganze Text kommen aus daten_<id>_x.js, die erst nach dem Zeichnen geladen wird.
        for p in profile.aktive():
            haupt, extra = [], {}
            for a in autos:
                if a["pr"] != p.id:
                    continue
                fo, b, bu = a.get("fo") or [], a.get("b") or "", a.get("bu") or ""
                kurz = dict(a, fo=fo[:1], fz=len(fo))
                if len(b) > 300:
                    kurz["b"] = b[:300] + " …"
                if len(bu) > 300:
                    kurz["bu"] = bu[:300] + " …"
                haupt.append(kurz)
                if len(fo) > 1 or len(b) > 300 or len(bu) > 300:
                    extra[a["k"]] = [fo, b, bu]
            teil = json.dumps(haupt, ensure_ascii=False, separators=(",", ":"))
            (BERICHT_DATEI.parent / f"daten_{p.id}.js").write_text(
                "window.AUTODATEN=" + teil.replace("</", "<\\/") + ";", encoding="utf-8")
            (BERICHT_DATEI.parent / f"daten_{p.id}_x.js").write_text(
                "window.AUTOEXTRA&&AUTOEXTRA(" + json.dumps(extra, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ");",
                encoding="utf-8")
        daten = "(window.AUTODATEN || [])"
        _app_dateien(BERICHT_DATEI.parent)
        lader = ("<script>(function(){var p='c5';try{p=localStorage.getItem('c5-profil')||'c5'}catch(e){}"
                 "var h=location.hash.match(/[#&]p=(\\w+)/);if(h){p=h[1];try{localStorage.setItem('c5-profil',p)}catch(e){}}"
                 f"var P={json.dumps(list(profil_namen))};if(P.indexOf(p)<0)p=P[0];"
                 f"document.write('<script src=\"daten_'+p+'.js?v={version}\"><\\/script>');}})();</script>")
    else:
        daten = json.dumps(autos, ensure_ascii=False).replace("</", "<\\/")
        lader = ""
    links = ""
    # Japan/Export-Links gelten für alle Profile – für die C6 eine Kopie mit "c6"
    japan_c6 = []
    if "c6" in {p.id for p in profile.aktive()}:
        start = SUCHLINKS.index(next(e for e in SUCHLINKS if isinstance(e, str) and e.startswith("Japan")))
        for e in SUCHLINKS[start:]:
            if isinstance(e, str) and not e.startswith("Japan"):
                break
            japan_c6.append(e.replace("Exportbörsen", "Exportbörsen für die C6") if isinstance(e, str) else tuple(e[:3]) + ("c6",))
    for eintrag in SUCHLINKS + SUCHLINKS_C6 + japan_c6 + SUCHLINKS_C7 + SUCHLINKS_S197 + SUCHLINKS_BMW + SUCHLINKS_AUDI:
        if isinstance(eintrag, str):
            pr = "s4b5 s4b8 s4b9 s5_8t s5b9 s6c7 s7c7" if "Audi" in eintrag else "bmw5f bmw5g bmw5d" if "BMW" in eintrag else "s550" if "S550" in eintrag else "s197" if "Mustang" in eintrag else "c7z06" if "Z06" in eintrag else "c6" if "C6" in eintrag else "c5"
            links += f'<h4 data-pr="{pr}">{eintrag}</h4>'
        else:
            f, n, u = eintrag[:3]
            pr = eintrag[3] if len(eintrag) > 3 else "c5"
            links += f'<a data-pr="{pr}" href="{u}" target="_blank" rel="noopener noreferrer">{f} {n}</a>'
    html = (VORLAGE.replace("__DATEN_LADER__", lader).replace("__DATEN__", daten)
                   .replace("__ANZAHL__", json.dumps(anzahl))
                   .replace("__WAECHTER__", json.dumps(_waechter_bericht(db), ensure_ascii=False).replace("</", "<\\/"))
                   .replace("__SUCHLINKS__", links)
                   .replace("__HEIMAT__", json.dumps(
                       {"name": HEIMAT_NAME, "lat": E.HEIMAT_LAT, "lon": E.HEIMAT_LON} if E.HEIMAT_LAT is not None else None,
                       ensure_ascii=False))
                   .replace("__STAND__", datetime.now().strftime("%d.%m.%Y, %H:%M Uhr"))
                   .replace("__MARKT__", json.dumps(markt))
                   .replace("__RUECKRUFE__", json.dumps(rueckrufe, ensure_ascii=False).replace("</", "<\\/"))
                   .replace("__SCHN__", str(E.SCHNAEPPCHEN_AB_PROZENT))
                   .replace("__PROFILE__", json.dumps(profil_namen, ensure_ascii=False))
                   .replace("__IMPORT_CH__", json.dumps({
                       "chf_in_eur": round(waehrung.kurse().get("CHF", E.EURO_KURS["CHF"]), 4),
                       "transport_usa": E.CH_TRANSPORT_USA, "transport_japan": E.CH_TRANSPORT_JAPAN, "transport_europa": E.CH_TRANSPORT_EUROPA,
                       "zoll": E.CH_ZOLL_EUR, "autosteuer": E.CH_AUTOMOBILSTEUER, "mwst": E.CH_MWST,
                       "pruefung_usa": E.CH_PRUEFUNG_USA, "pruefung_europa": E.CH_PRUEFUNG_EUROPA,
                       "auktion": E.AUKTION_GEBUEHR_USA}))
                   .replace("__HERO__", _hero_bilder())
                   .replace("__KI_BERATER__", (Path(__file__).parent / "ki_berater.js").read_text(encoding="utf-8").replace("</", "<\\/"))
                   .replace("__ABGLEICH__", (Path(__file__).parent / "abgleich.js").read_text(encoding="utf-8").replace("</", "<\\/"))
                   .replace("__CLOUD__", "true" if E.CLOUD else "false")
                   .replace("__DATEN_VERSION__", version)
                   .replace("__PROFIL_KURZ__", json.dumps({p.id: p.kurz for p in profile.aktive()}, ensure_ascii=False)))
    BERICHT_DATEI.write_text(html, encoding="utf-8")
    try:
        mobilede_seite(BERICHT_DATEI.parent)
    except Exception as f:  # noqa: BLE001 – die Hauptseite soll trotzdem entstehen
        print(f"  mobilede.html nicht erstellt: {f}")
    _app_symbol(BERICHT_DATEI.parent / "icon.png")
    _app_symbol(BERICHT_DATEI.parent / "icon-192.png", 192)
    _app_symbol(BERICHT_DATEI.parent / "icon-512.png", 512)
    _aufs_handy(html)
    return str(BERICHT_DATEI)


def _aufs_handy(html: str):
    """Kopiert die Übersicht in den OneDrive-Ordner, damit sie auch auf dem Handy da ist.
    Die Fotos verweisen dort auf die Original-Fotos im Internet (die lokalen gibt es nur am PC)."""
    ordner = E.HANDY_ORDNER
    if ordner == "":
        return
    if ordner is None:
        onedrive = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer")
        if not onedrive or not Path(onedrive).is_dir():
            return
        ordner = Path(onedrive) / "Corvette"
    ordner = Path(ordner)
    try:
        ordner.mkdir(parents=True, exist_ok=True)
        # lokale Fotos (daten/fotos/…) gibt es auf dem Handy nicht -> Online-Foto benutzen
        handy = re.sub(r'"img": "daten/fotos/[^"]+", "fo": \["([^"]*)"', r'"img": "\1", "fo": ["\1"', html)
        (ordner / "corvette_angebote.html").write_text(handy, encoding="utf-8")
    except OSError as f:
        print(f"  Konnte Übersicht nicht nach {ordner} kopieren: {f}")


VORLAGE = r"""<!DOCTYPE html>
<html lang="de">
<head>
<script>window.__fehler=[];addEventListener('error',function(e){__fehler.push(String(e.message))});</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Corvette">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#111827">
<link rel="apple-touch-icon" href="icon.png">
<link rel="manifest" href="manifest.json">
<link rel="icon" href="icon.png">
<title>Corvette – alle Angebote</title>
<style>
  :root {
    --bg: #f3f4f6; --karte: #fff; --text: #111827; --leise: #6b7280; --linie: #e5e7eb;
    --akzent: #b91c1c; --akzent-hell: #fee2e2;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font: 15px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
         background: var(--bg); color: var(--text); }
  header { background: #111827; color: #fff; padding: 16px 20px; }
  header h1 { margin: 0; font-size: 1.35rem; letter-spacing: .2px; }
  header p { margin: 4px 0 0; color: #9ca3af; font-size: .88rem; }
  .filter { position: static; background: #fff; border-bottom: 1px solid var(--linie);
            padding: 10px 20px; display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: end; }
  .filter label { display: flex; flex-direction: column; font-size: .72rem; color: var(--leise);
                  text-transform: uppercase; letter-spacing: .4px; gap: 3px; }
  .filter select, .filter input { font: inherit; font-size: .92rem; padding: 7px 9px; border: 1px solid #d1d5db;
                  border-radius: 8px; background: #fff; color: var(--text); min-width: 0; }
  .filter input[type=search] { width: 200px; }
  .filter .zahl { width: 110px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip { border: 1px solid #d1d5db; border-radius: 999px; padding: 6px 11px; font-size: .84rem;
          cursor: pointer; user-select: none; background: #fff; }
  .chip.an { background: #111827; color: #fff; border-color: #111827; }
  .filter-knopf { display: none; }
  button.leer { font: inherit; font-size: .85rem; border: 0; background: none; color: var(--akzent);
                cursor: pointer; padding: 8px 4px; }
  .info { padding: 12px 20px 0; color: var(--leise); font-size: .9rem; }
  main { padding: 12px 20px 40px; display: grid; gap: 16px;
         grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); }
  .auto { background: var(--karte); border-radius: 14px; overflow: hidden; display: flex; flex-direction: column;
          box-shadow: 0 1px 2px rgba(0,0,0,.06), 0 1px 8px rgba(0,0,0,.04); }
  .auto.weg { opacity: .62; }
  .bild { position: relative; aspect-ratio: 4/3; background: #e5e7eb; cursor: pointer; }
  .bild img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .kein-foto { width: 100%; height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center;
               text-align: center; color: #9ca3af; font-size: 1.6rem; line-height: 1.3; background: #f3f4f6; }
  .kein-foto small { font-size: .78rem; }
  .bild .anzahl { position: absolute; right: 8px; bottom: 8px; background: rgba(0,0,0,.65); color: #fff;
                  font-size: .78rem; padding: 2px 8px; border-radius: 999px; }
  .marken { position: absolute; left: 8px; top: 8px; display: flex; flex-wrap: wrap; gap: 5px; }
  .marke { font-size: .72rem; font-weight: 600; padding: 3px 8px; border-radius: 6px; color: #fff; }
  .neu-laden { font: inherit; font-size: .8rem; background: transparent; color: inherit; cursor: pointer;
               border: 1px solid rgba(255,255,255,.5); border-radius: 12px; padding: 1px 10px; margin-left: 4px; }
  .heimat-zeile { margin: 2px 0 0; font-size: .85rem; opacity: .9; }
  .heimat-zeile button { font: inherit; font-size: .8rem; background: transparent; color: inherit;
                         border: 1px solid rgba(255,255,255,.5); border-radius: 12px; padding: 1px 10px; cursor: pointer; }
  header { padding-top: max(12px, env(safe-area-inset-top)); }
  .m-gesehen { background: rgba(17,24,39,.72); font-weight: 500; }
  .m-neu { background: #2563eb; } .m-weg { background: #374151; } .m-billiger { background: #059669; }
  .m-teurer { background: #d97706; }
  .inhalt { padding: 12px 14px 14px; display: flex; flex-direction: column; gap: 6px; flex: 1; }
  .preis { font-size: 1.35rem; font-weight: 700; }
  .preis small { font-size: .8rem; color: var(--leise); font-weight: 500; margin-left: 6px; }
  .titel { font-weight: 600; font-size: .96rem; }
  .fakten { display: flex; flex-wrap: wrap; gap: 4px 12px; color: #374151; font-size: .88rem; }
  .zustand { align-self: flex-start; font-size: .78rem; font-weight: 600; padding: 3px 9px; border-radius: 6px; }
  .z-Totalschaden { background: #fee2e2; color: #991b1b; }
  .z-Unfall { background: #ffedd5; color: #9a3412; }
  .z-Defekt { background: #ede9fe; color: #5b21b6; }
  .z-Gebraucht { background: #f3f4f6; color: #374151; }
  .z-Clean { background: #dcfce7; color: #166534; }
  .ort { color: var(--leise); font-size: .86rem; }
  .klein { color: var(--leise); font-size: .78rem; }
  details { font-size: .85rem; }
  details summary { cursor: pointer; color: var(--leise); }
  details p { white-space: pre-line; margin: 6px 0; max-height: 240px; overflow: auto; }
  .knoepfe { display: flex; gap: 8px; margin-top: auto; padding-top: 6px; }
  .knoepfe a { flex: 1; text-align: center; text-decoration: none; padding: 9px; border-radius: 9px;
               font-weight: 600; font-size: .88rem; }
  .k1 { background: var(--akzent); color: #fff; } .k2 { background: #f3f4f6; color: var(--text); }
  .leer-hinweis { grid-column: 1/-1; text-align: center; color: var(--leise); padding: 40px; }
  .fgruppe { width: 100%; border-top: 1px solid var(--linie); padding-top: 10px; }
  .fgruppe:first-of-type { border-top: 0; padding-top: 0; }
  .fg-titel { margin: 0 0 8px; font-family: var(--kopf-schrift, inherit); font-size: .86rem; font-weight: 800;
              text-transform: uppercase; letter-spacing: .9px; color: var(--akzent); }
  .fgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); gap: 10px 12px; align-items: end; }
  .fgrid .breit { grid-column: 1 / -1; }
  .fg-hinweis { text-transform: none; letter-spacing: 0; font-size: .95em; opacity: .8; }
  .fgrid label, .fgrid .land-feld { width: auto !important; }
  .fgrid input, .fgrid select { width: 100%; }
  .filter .fgrid input[type=search] { width: 100%; }
  .z06-box { width: 100%; }
  .z06-box .fg-titel { color: #92400e; }
  #f-reset { width: 100%; text-align: center; font-weight: 600; }
  @media (max-width: 700px) { .fgrid { grid-template-columns: 1fr 1fr; } }
  .mehr-filter { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: end; width: 100%; padding-top: 8px; }
  .mehr-box { width: 100%; border-top: 1px dashed var(--linie); padding-top: 6px; }
  .mehr-box > summary { cursor: pointer; font-size: .85rem; font-weight: 600; color: #374151; padding: 4px 0; }
  .nach-oben { position: fixed; right: 16px; bottom: 16px; z-index: 15; display: none; font: inherit; font-weight: 600;
               font-size: .9rem; padding: 10px 16px; border-radius: 999px; border: 0; background: #111827; color: #fff;
               box-shadow: 0 4px 14px rgba(0,0,0,.25); cursor: pointer; }
  .nach-oben.sichtbar { display: block; }
  .chip.aus { background: #fff; color: var(--text); border-color: #d1d5db; }
  .chip.aus.an { background: #0f766e; color: #fff; border-color: #0f766e; }
  .chip small { opacity: .7; }
  .land-feld { display: flex; flex-direction: column; gap: 4px; }
  .land-titel { font-size: .8rem; color: var(--leise); }
  .land-auswahl { border: 1px solid #d1d5db; border-radius: 8px; background: #fff; }
  .land-auswahl summary { padding: 8px 10px; cursor: pointer; list-style: none; }
  .land-auswahl summary::after { content: " ▾"; color: var(--leise); }
  .land-auswahl[open] summary::after { content: " ▴"; }
  .land-auswahl .chips { padding: 0 10px 10px; }
  .land-schnell { display: flex; flex-wrap: wrap; gap: 6px; padding: 0 10px 8px; }
  .land-schnell button { font: inherit; font-size: .8rem; border: 1px solid #d1d5db; background: #f9fafb;
                         border-radius: 6px; padding: 4px 9px; cursor: pointer; }
  .ausst { display: flex; flex-wrap: wrap; gap: 4px; }
  .ausst span { font-size: .72rem; background: #ecfeff; color: #155e75; border-radius: 5px; padding: 2px 6px; }
  .m-vermutlich { background: #7c3aed; } .m-gruppe { background: #0f766e; }
  .reiter-leiste { display: flex; gap: 4px; overflow-x: auto; padding: 8px 10px 0; background: #f9fafb;
                   border-bottom: 1px solid var(--linie); scrollbar-width: thin; }
  .reiter { flex: 0 0 auto; font: inherit; font-size: .8rem; border: 1px solid var(--linie); border-bottom: 0;
            background: #eef0f3; color: #374151; padding: 6px 9px; border-radius: 8px 8px 0 0; cursor: pointer;
            text-align: left; line-height: 1.25; }
  .reiter.an { background: #fff; color: var(--text); font-weight: 600; box-shadow: 0 -2px 0 var(--akzent) inset; }
  .reiter small { display: block; font-weight: 500; color: var(--leise); font-size: .72rem; }
  .gruppen-kopf { font-size: .8rem; color: #0f766e; padding: 6px 12px 0; background: #f9fafb; }
  .art { font-size: .78rem; color: var(--leise); font-weight: 500; }
  .profile { display: flex; gap: 6px; flex-wrap: wrap; margin: 8px 0 4px; }
  .profile .profil { font: inherit; font-size: .9rem; border: 1px solid rgba(255,255,255,.4); background: transparent;
                     color: inherit; border-radius: 18px; padding: 5px 14px; cursor: pointer; }
  .profile .profil.an { background: #fff; color: #111827; font-weight: 700; }
  .profile .profil small { opacity: .7; }
  .z06-box { border: 1px solid #fde68a; background: #fffbeb; border-radius: 10px; padding: 8px 10px; margin-bottom: 8px; }
  .z06-box[hidden] { display: none; }
  .paket { font-size: .8rem; margin: 4px 0; color: #374151; }
  .paket .pk { display: inline-block; padding: 1px 7px; border-radius: 6px; background: #e5e7eb; }
  .paket .pk-3 { background: #fef3c7; color: #92400e; } .paket .pk-2 { background: #e0f2fe; color: #075985; }
  .mk-kurz { font-size: .78rem; color: #374151; margin-top: 6px; }
  #liste .merkmale { display: none; }
  .merkmale { margin: 12px 0; padding: 12px; border: 1px solid #e5e7eb; border-radius: 10px; background: #fafafa; }
  #d-info .mk-kurz { display: none; }
  .mk-kopf { font-weight: 700; font-size: 1rem; margin-bottom: 4px; }
  .mk-titel { font-weight: 600; font-size: .88rem; margin: 10px 0 4px; }
  .mk-chips span { display: inline-block; background: #ecfdf5; color: #065f46; border-radius: 6px; padding: 2px 8px; margin: 2px 3px 2px 0; font-size: .8rem; }
  .mk-liste { margin: 0; padding-left: 18px; font-size: .84rem; }
  .mk-liste li { margin: 3px 0; }
  .mk-liste q { display: block; color: #6b7280; font-style: italic; font-size: .78rem; }
  .mk-ma b { color: #b91c1c; } .mk-re b { color: #1d4ed8; } .mk-um b { color: #7c3aed; } .mk-pl b { color: #047857; }
  .mk-hinweis { font-size: .74rem; color: #6b7280; margin: 10px 0 4px; }
  .mk-seite, .mk-check { font-size: .8rem; margin-top: 6px; }
  .mk-check li { margin: 3px 0; color: #6b7280; } .mk-check li.erwaehnt { color: #111827; font-weight: 600; }
  .inhalt details p:last-child { white-space: pre-line; }
  .restzeit { display: inline-block; margin: 4px 0 2px; padding: 3px 9px; border-radius: 7px; font-size: .85rem;
              font-weight: 600; background: #eff6ff; color: #1d4ed8; }
  .restzeit small { font-weight: 400; }
  .restzeit.bald { background: #fff7ed; color: #c2410c; }
  .restzeit.gleich { background: #fee2e2; color: #b91c1c; animation: blinken 1.2s infinite; }
  .restzeit.vorbei { background: #f3f4f6; color: #6b7280; }
  @keyframes blinken { 50% { opacity: .55; } }
  .gebot-stand { font-size: .72rem; color: var(--leise); }
  .m-gebot { background: #dbeafe; color: #1e40af; }
  .weg-dist { color: #0f766e; font-weight: 600; }
  .suchlinks { margin: 12px 20px 0; background: #fff; border-radius: 12px; padding: 10px 14px; font-size: .88rem; }
  .suchlinks summary { cursor: pointer; font-weight: 600; }
  .suchlinks p { color: var(--leise); margin: 8px 0; }
  .suchlinks .links { display: flex; flex-wrap: wrap; gap: 6px; }
  .suchlinks h4 { width: 100%; margin: 10px 0 2px; font-size: .8rem; color: var(--leise); font-weight: 600; }
  .suchlinks a { text-decoration: none; border: 1px solid #d1d5db; border-radius: 999px; padding: 5px 10px;
                 color: var(--text); background: #f9fafb; }
  .m-deal { background: #15803d; } .m-teuer2 { background: #9ca3af; }
  .import { font-size: .84rem; background: #eff6ff; color: #1e3a8a; border-radius: 8px; padding: 5px 9px; }
  .import summary { color: #1e3a8a; }
  .import table, .markt table { border-collapse: collapse; width: 100%; font-size: .82rem; margin-top: 4px; }
  .import td, .markt td, .markt th { padding: 2px 6px; border-bottom: 1px solid #dbeafe; }
  .import td:last-child, .markt td { text-align: right; }
  .markt th { text-align: right; color: var(--leise); font-weight: 600; }
  .markt td:first-child, .markt th:first-child { text-align: left; }
  .deal { font-size: .82rem; color: #15803d; font-weight: 600; }
  .deal.teuer { color: #b45309; } .deal.pruefen { color: #9a3412; font-weight: 500; }
  .k-markt.pruefen { background: #ffedd5; color: #9a3412; } html.dunkel .k-markt.pruefen { background: #431407; color: #fdba74; }
  .vin-ok { color: #15803d; } .vin-warn { color: #b91c1c; font-weight: 600; }
  .rueck li { margin: 3px 0; }
  .stern { position: absolute; right: 8px; top: 8px; width: 38px; height: 38px; border-radius: 50%; border: 0;
           background: rgba(0,0,0,.55); color: #fff; font-size: 1.25rem; cursor: pointer; line-height: 38px; padding: 0; }
  .stern.an { background: #f59e0b; }
  .gemerkt { font-size: .82rem; background: #fffbeb; color: #92400e; border-radius: 8px; padding: 5px 9px; }
  .gemerkt textarea { width: 100%; margin-top: 4px; font: inherit; font-size: .85rem; border: 1px solid #fcd34d;
                      border-radius: 6px; padding: 5px; min-height: 48px; resize: vertical; }
  .merk-knopf { font: inherit; font-size: .85rem; border: 1px solid #f59e0b; background: #fffbeb; color: #92400e;
                border-radius: 8px; padding: 7px 10px; cursor: pointer; }
  #galerie { position: fixed; inset: 0; background: rgba(0,0,0,.92); z-index: 20; display: none;
             align-items: center; justify-content: center; touch-action: pan-y; }
  #galerie.offen { display: flex; }
  #galerie img { max-width: 100vw; max-height: 86vh; object-fit: contain; }
  #galerie button { position: absolute; background: rgba(255,255,255,.15); color: #fff; border: 0;
                    font-size: 1.8rem; width: 52px; height: 52px; border-radius: 50%; cursor: pointer; }
  #g-zu { top: 14px; right: 14px; } #g-vor { right: 14px; } #g-zurueck { left: 14px; }
  #g-text { position: absolute; bottom: 16px; color: #d1d5db; font-size: .9rem; }
  #galerie { z-index: 40; }
  /* Detailansicht */
  #detail { position: fixed; inset: 0; background: rgba(15,23,42,.75); z-index: 30; display: none; overflow-y: auto; }
  #detail.offen { display: block; }
  .d-fenster { background: #fff; max-width: 1100px; margin: 24px auto; border-radius: 14px; overflow: hidden; position: relative;
               display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); }
  .d-fotos { background: #111; display: flex; flex-direction: column; }
  .d-gross { position: relative; aspect-ratio: 4 / 3; display: flex; align-items: center; justify-content: center; cursor: zoom-in; }
  .d-gross img { width: 100%; height: 100%; object-fit: contain; }
  .d-gross .kein-foto { background: #1f2937; color: #9ca3af; }
  .d-gross button { position: absolute; top: 50%; transform: translateY(-50%); background: rgba(0,0,0,.45); color: #fff; border: 0;
                    font-size: 1.8rem; width: 46px; height: 46px; border-radius: 50%; cursor: pointer; }
  #d-zurueck { left: 10px; } #d-vor { right: 10px; }
  #d-nr { position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%); background: rgba(0,0,0,.55); color: #fff;
          font-size: .8rem; padding: 3px 10px; border-radius: 10px; }
  .d-daumen { display: flex; gap: 6px; padding: 8px; overflow-x: auto; flex-wrap: wrap; max-height: 230px; overflow-y: auto; }
  .d-daumen img { width: 78px; height: 58px; object-fit: cover; border-radius: 5px; cursor: pointer; opacity: .6; border: 2px solid transparent; }
  .d-daumen img.an { opacity: 1; border-color: #dc2626; }
  .d-info { max-height: calc(100vh - 48px); overflow-y: auto; }
  .d-info .bild, .d-info .stern { display: none; }
  #d-zu { position: absolute; top: 10px; right: 10px; z-index: 2; background: rgba(0,0,0,.6); color: #fff; border: 0;
          font-size: 1.6rem; width: 42px; height: 42px; border-radius: 50%; cursor: pointer; }
  .titel { cursor: pointer; }
  @media (max-width: 800px) {
    .d-fenster { grid-template-columns: 1fr; margin: 0; border-radius: 0; min-height: 100vh; }
    .d-info { max-height: none; }
    .d-daumen { flex-wrap: nowrap; max-height: none; }
  }
  @media (max-width: 700px) {
    header { padding: 12px 14px; }
    .filter { padding: 10px 14px; position: static; }
    .filter.zu > :not(.filter-knopf) { display: none; }
    .filter-knopf { display: block; width: 100%; font: inherit; font-weight: 600; padding: 9px;
                    border-radius: 9px; border: 1px solid #d1d5db; background: #fff; }
    .filter label, .filter input[type=search] { width: 100%; }
    .filter .zahl { width: 100%; }
    .filter .halb { width: calc(50% - 6px); }
    main { padding: 12px 12px 40px; grid-template-columns: 1fr; }
    .info { padding: 10px 14px 0; }
    #galerie button { width: 44px; height: 44px; }
  }
</style>
<style>
  /* ---- Dunkelmodus (🌙 oben rechts) ---- */
  .dunkel-knopf { position: absolute; top: max(12px, env(safe-area-inset-top)); right: 14px; font-size: 1.15rem;
                  background: rgba(255,255,255,.12); border: 0; color: #fff; border-radius: 999px;
                  width: 38px; height: 38px; cursor: pointer; }
  header { position: relative; padding-right: 64px; }
  html.dunkel { color-scheme: dark; --bg: #0b0f17; --karte: #151b26; --text: #e5e7eb; --leise: #9ca3af; --linie: #2a3343;
                --akzent-hell: #3b1212; }
  html.dunkel header { background: #05070b; }
  html.dunkel .filter, html.dunkel .suchlinks, html.dunkel .d-fenster { background: #151b26; }
  html.dunkel select, html.dunkel input, html.dunkel textarea, html.dunkel .filter-knopf,
  html.dunkel .chip, html.dunkel .chip.aus, html.dunkel .land-auswahl, html.dunkel .land-schnell button,
  html.dunkel .suchlinks a, html.dunkel .leer { background: #1f2734; color: #e5e7eb; border-color: #374151; }
  html.dunkel .chip.an { background: #e5e7eb; color: #111827; border-color: #e5e7eb; }
  html.dunkel .chip.aus.an { background: #0f766e; color: #fff; border-color: #0f766e; }
  html.dunkel .fakten, html.dunkel .paket, html.dunkel .mk-kurz, html.dunkel .mehr-box > summary { color: #cbd5e1; }
  html.dunkel .z-Gebraucht, html.dunkel .k2, html.dunkel .kein-foto, html.dunkel .restzeit.vorbei { background: #1f2734; color: #cbd5e1; }
  html.dunkel .reiter-leiste, html.dunkel .gruppen-kopf { background: #111722; }
  html.dunkel .reiter { background: #1f2734; color: #cbd5e1; }
  html.dunkel .reiter.an { background: #151b26; color: #e5e7eb; }
  html.dunkel .gruppen-kopf { color: #5eead4; }
  html.dunkel .z06-box, html.dunkel .gemerkt, html.dunkel .merk-knopf { background: #2a2210; color: #fcd34d; border-color: #78590f; }
  html.dunkel .import { background: #13223d; color: #bfdbfe; }
  html.dunkel .restzeit.bald { background: #3a1d0b; color: #fdba74; }
  html.dunkel .mk-check li.erwaehnt { color: #f3f4f6; }
  html.dunkel .mk-chips span { background: #0f2e24; color: #a7f3d0; }
  html.dunkel .paket .pk { background: #374151; color: #f3f4f6; }
  html.dunkel .paket .pk-3 { background: #4a3410; color: #fde68a; } html.dunkel .paket .pk-2 { background: #0c2f45; color: #bae6fd; }
  html.dunkel .profile .profil.an { background: #e5e7eb; color: #111827; }
  html.dunkel a { color: #93c5fd; }
  html.dunkel .k1, html.dunkel .suchlinks a { color: inherit; }
  html.dunkel .k1 { color: #fff; }

  /* ================= Corvette-Look: Torch Red, Rennstreifen, Carbon ================= */
  :root { --akzent: #d1091c; --akzent-dunkel: #8f0613; --akzent-hell: #fde8ea; --bg: #eceef2;
          --kopf-schrift: "Avenir Next Condensed", "Barlow Condensed", "Roboto Condensed", "Arial Narrow", system-ui, sans-serif;
          --schatten: 0 1px 2px rgba(15,18,25,.06), 0 8px 24px rgba(15,18,25,.08); }
  body { background: radial-gradient(1200px 500px at 80% -10%, rgba(209,9,28,.07), transparent 60%), var(--bg);
         background-attachment: fixed; }

  /* Kopf: Carbon-Muster, Verlauf ins Rote, zwei Rennstreifen */
  header { position: relative; overflow: hidden; color: #fff; padding: 20px 20px 34px;
           padding-top: max(20px, env(safe-area-inset-top));
           background:
             repeating-linear-gradient(45deg, rgba(255,255,255,.025) 0 2px, transparent 2px 6px),
             repeating-linear-gradient(-45deg, rgba(255,255,255,.025) 0 2px, transparent 2px 6px),
             linear-gradient(120deg, #07080b 0%, #121319 55%, #3a050b 100%); }
  header::before, header::after { content: ""; position: absolute; top: -20%; bottom: -20%; width: 18px;
           background: var(--akzent); transform: skewX(-18deg); opacity: .9; pointer-events: none; }
  header::before { right: 92px; } header::after { right: 122px; width: 8px; opacity: .55; }
  header > * { position: relative; z-index: 1; }
  header h1 { font-family: var(--kopf-schrift); font-weight: 800; text-transform: uppercase; letter-spacing: 1.2px;
              font-size: 1.75rem; line-height: 1.05; margin: 0 0 6px; padding-right: 70px; }
  header h1::after { content: ""; display: block; width: 54px; height: 4px; margin-top: 8px; border-radius: 2px;
                     background: linear-gradient(90deg, var(--akzent), #ff5a5a); }
  header p { color: #b4b8c2; }

  /* Reiter C5 / C7 Z06 */
  .profile { margin: 12px 0 6px; }
  .profile .profil { border: 1px solid rgba(255,255,255,.18); background: rgba(255,255,255,.06); color: #e5e7eb;
                     font-family: var(--kopf-schrift); font-weight: 700; text-transform: uppercase; letter-spacing: .8px;
                     padding: 7px 16px; backdrop-filter: blur(6px); }
  .profile .profil.an { background: var(--akzent); border-color: var(--akzent); color: #fff;
                        box-shadow: 0 6px 18px rgba(209,9,28,.45); }
  .profile .profil small { background: rgba(0,0,0,.25); border-radius: 999px; padding: 1px 7px; margin-left: 4px; opacity: 1; }
  .neu-laden, .heimat-zeile button { border-color: rgba(255,255,255,.3); background: rgba(255,255,255,.06); }
  .dunkel-knopf { background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.2); }

  /* Filter als schwebende Karte, die in den Kopf hineinragt */
  .filter { margin: -20px 14px 0; border-radius: 18px; border: 1px solid var(--linie); box-shadow: var(--schatten);
            position: relative; z-index: 2; padding: 14px 18px; }
  .filter select, .filter input { border-radius: 10px; border-color: #d6d9e0; }
  .filter select:focus, .filter input:focus { outline: 2px solid rgba(209,9,28,.35); border-color: var(--akzent); }
  .chip { border-color: #d6d9e0; transition: background .15s, color .15s; }
  .chip.an { background: var(--akzent); border-color: var(--akzent); color: #fff; }
  .filter-knopf { font-family: var(--kopf-schrift); text-transform: uppercase; letter-spacing: .8px; }
  .z06-box { border-radius: 14px; }

  /* Karten */
  main { gap: 20px; }
  .auto { border-radius: 20px; box-shadow: var(--schatten); border: 1px solid rgba(15,18,25,.04);
          transition: transform .18s ease, box-shadow .18s ease; }
  @media (hover: hover) { .auto:hover { transform: translateY(-3px); box-shadow: 0 2px 4px rgba(15,18,25,.06), 0 16px 36px rgba(15,18,25,.14); } }
  .bild { aspect-ratio: 16/10.5; }
  .bild::after { content: ""; position: absolute; inset: auto 0 0 0; height: 45%; pointer-events: none;
                 background: linear-gradient(to top, rgba(0,0,0,.45), transparent); }
  .bild img { transition: transform .4s ease; }
  @media (hover: hover) { .auto:hover .bild img { transform: scale(1.03); } }
  .bild .anzahl { z-index: 1; backdrop-filter: blur(6px); background: rgba(0,0,0,.5); }
  .marken { z-index: 1; }
  .marke { border-radius: 999px; padding: 3px 10px; box-shadow: 0 2px 8px rgba(0,0,0,.25); letter-spacing: .2px; }
  .m-neu { background: linear-gradient(135deg, var(--akzent), #ff3b3b); }
  .stern { background: rgba(255,255,255,.85); backdrop-filter: blur(6px); box-shadow: 0 2px 10px rgba(0,0,0,.2); z-index: 1; }
  .inhalt { padding: 14px 16px 16px; gap: 7px; }
  .preis { font-family: var(--kopf-schrift); font-weight: 800; font-size: 1.7rem; letter-spacing: .3px; line-height: 1.1; }
  .titel { font-weight: 700; font-size: 1rem; line-height: 1.3; }
  .fakten { gap: 5px; }
  .fakten > span { background: var(--bg); border-radius: 999px; padding: 2px 9px; font-size: .82rem; }
  .zustand { border-radius: 999px; padding: 3px 11px; }
  .k1 { background: linear-gradient(135deg, var(--akzent), var(--akzent-dunkel)); border-radius: 10px;
        box-shadow: 0 4px 14px rgba(209,9,28,.3); font-weight: 600; }
  .k2 { border-radius: 10px; }
  .reiter-leiste { padding-top: 10px; }
  .reiter.an { box-shadow: 0 -3px 0 var(--akzent) inset; }
  .gruppen-kopf { font-weight: 600; }
  .suchlinks { border-radius: 16px; box-shadow: var(--schatten); border: 1px solid var(--linie); }
  .info { font-weight: 500; }
  .d-fenster { border-radius: 20px; }

  /* Dunkelmodus passend zum Look */
  html.dunkel { --bg: #0a0c11; --karte: #141821; --linie: #222836; --akzent-hell: #3a0b10;
                --schatten: 0 1px 2px rgba(0,0,0,.4), 0 10px 30px rgba(0,0,0,.45); }
  html.dunkel body { background: radial-gradient(1200px 500px at 80% -10%, rgba(209,9,28,.12), transparent 60%), var(--bg); }
  html.dunkel .filter, html.dunkel .suchlinks, html.dunkel .d-fenster { background: #141821; border-color: #222836; }
  html.dunkel .auto { border-color: rgba(255,255,255,.04); }
  html.dunkel .fakten > span { background: #1d2330; }
  html.dunkel .chip.an { background: var(--akzent); border-color: var(--akzent); color: #fff; }
  html.dunkel .stern { background: rgba(20,24,33,.8); color: #fcd34d; }
  .stern { color: #111827; }
  .stern.an { background: #f59e0b; color: #fff; }
  .auto { cursor: pointer; }
  .zeiten { display: flex; flex-direction: column; gap: 1px; font-size: .8rem; color: var(--leise); }
  .zeiten b { color: var(--text); font-weight: 600; }
  .zeiten .klein { font-size: .74rem; }
  .ansicht { display: flex; gap: 6px; margin: 12px 20px 4px; padding: 4px; border-radius: 14px; background: #e5e7eb; overflow-x: auto; }
  .ansicht button { flex: 1; border: 0; background: transparent; border-radius: 10px; padding: 9px 10px; font-weight: 700; font-size: .9rem;
                    cursor: pointer; white-space: nowrap; color: #4b5563; font-family: inherit; }
  .ansicht button.an { background: #fff; color: #111827; box-shadow: 0 1px 4px rgba(0,0,0,.15); }
  .empf { margin: 0 20px 30px; display: grid; gap: 16px; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); align-items: start; }
  .empf-kopf, .empf-zwischen { grid-column: 1 / -1; }
  .empf-kopf { background: var(--karte, #fff); border-radius: 16px; padding: 14px 16px; box-shadow: 0 2px 10px rgba(0,0,0,.08); }
  .empf-kopf h2 { margin: 0 0 6px; }
  .empf-kopf p { margin: 6px 0; line-height: 1.45; font-size: .92rem; }
  .empf-ausst table { border-collapse: collapse; margin-top: 6px; font-size: .88rem; }
  .empf-ausst td { padding: 4px 10px 4px 0; border-top: 1px solid rgba(0,0,0,.06); }
  .empf-ausst summary { cursor: pointer; font-weight: 700; margin-top: 6px; }
  .empf-schalter { display: flex; gap: 8px; align-items: center; font-size: .9rem; margin: 8px 0 2px; cursor: pointer; }
  .empf-schalter input { width: 18px; height: 18px; }
  .empf-ausst th { text-align: left; font-size: .75rem; color: var(--leise); padding-right: 10px; }
  .klima { display: inline-block; font-size: .78rem; background: #f3f4f6; border-radius: 6px; padding: 1px 6px; margin-left: 4px; white-space: nowrap; }
  html.dunkel .klima { background: #262b36; }
  .weg-knopf { position: absolute; right: 54px; top: 8px; width: 38px; height: 38px; border-radius: 50%; border: 0; z-index: 1;
               background: rgba(255,255,255,.85); color: #6b7280; font-size: 1rem; font-weight: 700; cursor: pointer;
               box-shadow: 0 2px 10px rgba(0,0,0,.2); backdrop-filter: blur(6px); }
  .weg-knopf:hover { color: #dc2626; }
  html.dunkel .weg-knopf { background: rgba(31,36,48,.85); color: #9ca3af; }
  .k3-weg { flex: 0 0 46px; }
  .weg-karte { opacity: .9; }
  .weg-ohne { display: flex; align-items: center; justify-content: center; height: 100%; color: #6b7280; }
  .imp-knopf { margin-top: 8px; width: 100%; }
  .fahrplan { margin-top: 8px; } .fahrplan summary { cursor: pointer; }
  .fahrplan ol { list-style: none; padding: 0; margin: 8px 0; display: flex; flex-direction: column; gap: 8px; }
  .fahrplan li { display: flex; gap: 8px; align-items: flex-start; }
  .fp-sym { flex: 0 0 28px; height: 28px; border-radius: 50%; background: #e0e7ff; display: flex; align-items: center; justify-content: center; }
  .fahrplan small { color: var(--leise); }
  .imp-fenster { max-width: 560px; }
  .imp-zeile { display: flex; gap: 10px; align-items: flex-start; padding: 10px 2px; border-top: 1px solid rgba(0,0,0,.07); cursor: pointer; }
  .imp-zeile > input { width: 20px; height: 20px; margin-top: 2px; flex: none; }
  .imp-zeile > div { flex: 1; }
  .imp-wert { white-space: nowrap; } .imp-wert input { width: 70px; padding: 4px 6px; border-radius: 8px; border: 1px solid #d1d5db; font: inherit; }
  .diagramm { width: 100%; height: auto; display: block; margin-top: 6px; }
  .diagramm text { font-size: 12px; fill: #6b7280; } .diagramm .raster { stroke: #e5e7eb; }
  .legende { display: flex; gap: 14px; flex-wrap: wrap; font-size: .82rem; margin: 4px 0; }
  .legende i { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 5px; vertical-align: -1px; }
  .preis-kurve { margin: 8px 0; }
  .bj-zeile { display: flex; gap: 8px; align-items: center; margin: 4px 0; font-size: .82rem; }
  .bj-zeile > b { flex: 0 0 40px; }
  .bj-balken { flex: 1; display: flex; flex-direction: column; gap: 2px; }
  .bj-balken > div { min-width: 120px; border-radius: 5px; color: #fff; padding: 2px 6px; white-space: nowrap; }
  .kennzahlen { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin: 10px 0; }
  .kennzahlen > div { background: #f3f4f6; border-radius: 12px; padding: 10px; display: flex; flex-direction: column; }
  .kennzahlen b { font-size: 1.2rem; } .kennzahlen span { font-size: .78rem; color: var(--leise); }
  .verkauft { width: 100%; border-collapse: collapse; font-size: .86rem; }
  .verkauft td { padding: 6px 4px; border-top: 1px solid rgba(0,0,0,.07); vertical-align: top; }
  .verkauft tr { cursor: pointer; }
  .verkauft img { width: 72px; height: 54px; object-fit: cover; border-radius: 8px; }
  .karte-feld { height: 65vh; min-height: 380px; border-radius: 14px; margin-top: 8px; z-index: 0; }
  .karte-pop img { width: 200px; height: 120px; object-fit: cover; border-radius: 8px; display: block; margin-bottom: 4px; }
  .punkt { display: inline-block; width: 11px; height: 11px; border-radius: 50%; vertical-align: -1px; margin: 0 2px 0 8px; }
  html.dunkel .fp-sym { background: #312e81; }
  html.dunkel .kennzahlen > div { background: #262b36; }
  html.dunkel .diagramm .raster { stroke: #2a303c; }
  article.verschwindet { opacity: 0; transform: scale(.97); transition: opacity .35s, transform .35s; }
  .mehr-filter > summary { cursor: pointer; list-style: none; padding: 8px 0; }
  .mehr-filter > summary::-webkit-details-marker { display: none; }
  .mehr-filter[open] > summary { margin-bottom: 4px; }
  .mehr-zahl { color: var(--akzent, #d1091c); font-weight: 800; }
  .fg-unter { margin: 12px 0 6px; font-size: .78rem; color: var(--leise); text-transform: uppercase; letter-spacing: .05em; }
  .breit-feld { grid-column: 1 / -1; }
  .aktive-filter { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 6px 20px 0; }
  .aktive-filter:empty { display: none; }
  .af-titel { font-size: .8rem; color: var(--leise); font-weight: 700; }
  .af { border: 0; border-radius: 999px; padding: 5px 10px; background: #fee2e2; color: #991b1b; font-size: .82rem; cursor: pointer; font-family: inherit; }
  .af b { margin-left: 3px; }
  .af-alle { background: transparent; color: var(--leise); text-decoration: underline; }
  .weitere-seiten { margin: 30px 20px; opacity: .85; font-size: .9rem; }
  html.dunkel .af { background: #450a0a; color: #fca5a5; }
  @media (max-width: 700px) { .aktive-filter { margin-left: 10px; margin-right: 10px; } }
  .echt { margin: 4px 0; font-size: .82rem; font-weight: 700; padding: 3px 8px; border-radius: 6px; display: inline-block; }
  .echt.hoch { background: #fee2e2; color: #991b1b; }
  .echt.info { background: #f1f5f9; color: #475569; font-weight: 600; }
  .echt-box, .verhandlung { margin: 10px 0; padding: 10px 12px; border-radius: 10px; font-size: .88rem; line-height: 1.5; }
  .echt-box.hoch { background: #fef2f2; border: 1px solid #fecaca; }
  .echt-box.info { background: #f8fafc; border: 1px solid #e2e8f0; }
  .verhandlung { background: #f0fdf4; border: 1px solid #bbf7d0; }
  .vh-zahlen { display: flex; gap: 8px; margin: 6px 0; }
  .vh-zahlen span { flex: 1; background: #fff; border-radius: 8px; padding: 6px; text-align: center; font-size: .75rem; color: var(--leise); }
  .vh-zahlen b { font-size: .95rem; color: #166534; }
  .selten { margin: 4px 0; font-size: .8rem; color: #7c3aed; font-weight: 600; }
  .wo-zahlen { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin: 10px 0; }
  .wo-zahlen div { background: var(--karte, #fff); border: 1px solid var(--linie); border-radius: 10px; padding: 10px; font-size: .8rem; color: var(--leise); }
  .wo-zahlen b { display: block; font-size: 1.6rem; color: var(--text, #111); }
  .wo-trend { font-weight: 700; }
  .wo-zeile { display: flex; gap: 10px; align-items: center; width: 100%; text-align: left; background: none; border: 0; border-bottom: 1px solid var(--linie);
    padding: 8px 0; cursor: pointer; font: inherit; color: inherit; }
  .wo-zeile img, .wo-ohne { width: 84px; height: 60px; object-fit: cover; border-radius: 6px; flex: none; background: #e5e7eb; display: grid; place-items: center; }
  html.dunkel .echt.hoch, html.dunkel .echt-box.hoch { background: #450a0a; color: #fecaca; border-color: #7f1d1d; }
  html.dunkel .echt.info, html.dunkel .echt-box.info { background: #1e293b; color: #cbd5e1; border-color: #334155; }
  html.dunkel .verhandlung { background: #052e16; border-color: #166534; }
  html.dunkel .vh-zahlen span { background: #0f172a; }
  html.dunkel .vh-zahlen b { color: #86efac; }
  html.dunkel .selten { color: #c4b5fd; }
  .rep-hinweis { margin: 4px 0; font-size: .8rem; font-weight: 700; color: #b45309; }
  .rep-box { margin: 10px 0; padding: 10px 12px; border-radius: 10px; background: #fff7ed; border: 1px solid #fed7aa; font-size: .88rem; }
  .rep-zeile { display: flex; justify-content: space-between; gap: 10px; padding: 5px 0; border-bottom: 1px dashed #fed7aa; }
  .rep-zeile b { white-space: nowrap; }
  .rep-zeile.summe { border-bottom: 0; font-weight: 700; }
  .beleg { font-style: italic; }
  .ko { color: #b45309; font-size: .8rem; white-space: nowrap; }
  html.dunkel .rep-box { background: #431407; border-color: #9a3412; }
  html.dunkel .rep-zeile { border-color: #9a3412; }
  html.dunkel .rep-hinweis, html.dunkel .ko { color: #fdba74; }
  .checkliste { margin: 10px 0; padding: 8px 12px; border-radius: 10px; background: #fffbeb; border: 1px solid #fde68a; font-size: .88rem; }
  .checkliste > summary { cursor: pointer; font-weight: 700; }
  .chk { display: flex !important; gap: 8px; align-items: flex-start; margin: 6px 0; cursor: pointer; font-weight: 400; }
  .chk input { width: auto !important; margin-top: 3px; flex: none; }
  .chk input:checked + span { text-decoration: line-through; opacity: .6; }
  .wunsch-form { margin: 10px 0; }
  .wunsch-ausst { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .orange { color: #c2410c; font-size: .82rem; font-weight: 600; }
  html.dunkel .checkliste { background: #292524; border-color: #78350f; }
  .gruen { color: #15803d; font-weight: 700; } .rot { color: #b91c1c; font-weight: 700; }
  .empf-karte .empf-stern { z-index: 3; }
  .empf-karte { position: relative; background: var(--karte, #fff); border-radius: 16px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,.1); display: flex; flex-direction: column; }
  .empf-bild { position: relative; border: 0; padding: 0; cursor: pointer; background: #e5e7eb; aspect-ratio: 16 / 10; display: block; width: 100%; }
  .empf-bild img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .empf-bild .anzahl { position: absolute; right: 8px; bottom: 8px; background: rgba(0,0,0,.6); color: #fff; border-radius: 8px; padding: 2px 7px; font-size: .78rem; }
  .empf-platz { position: absolute; left: 10px; top: 10px; background: #111827; color: #fff; font-weight: 800; border-radius: 999px; padding: 4px 11px; font-size: .95rem; }
  .empf-inhalt { padding: 12px 14px 14px; display: flex; flex-direction: column; gap: 6px; }
  .empf-punkte { display: flex; align-items: center; gap: 8px; }
  .empf-punkte b { font-size: 1.3rem; } .empf-punkte small { color: var(--leise); }
  .empf-balken { flex: 1; height: 9px; border-radius: 99px; background: #e5e7eb; overflow: hidden; }
  .empf-balken i { display: block; height: 100%; border-radius: 99px; }
  .empf-warum { font-weight: 800; font-size: .8rem; text-transform: uppercase; letter-spacing: .04em; color: var(--leise); margin-top: 4px; }
  .empf-gruende { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; font-size: .86rem; line-height: 1.35; }
  .empf-gruende li { display: flex; gap: 8px; align-items: flex-start; }
  .empf-gruende li > span { flex: 0 0 34px; text-align: center; border-radius: 6px; font-weight: 800; font-size: .76rem; padding: 2px 0; background: #f3f4f6; color: #6b7280; }
  .empf-gruende li.plus > span { background: #dcfce7; color: #166534; }
  .empf-gruende li.minus > span { background: #fee2e2; color: #991b1b; }
  .k3-link { text-align: center; text-decoration: none; display: flex; align-items: center; justify-content: center; }
  .wieder-hinweis { font-size: .82rem; background: #eef2ff; color: #3730a3; border-radius: 8px; padding: 4px 8px; align-self: flex-start; }
  .wieder-zeitleiste { display: flex; align-items: stretch; gap: 8px; }
  .wieder-zeitleiste > div:not(.pfeil) { flex: 1; background: #f3f4f6; border-radius: 10px; padding: 8px 10px; display: flex; flex-direction: column; gap: 2px; font-size: .82rem; }
  .wieder-zeitleiste small { font-weight: 800; color: var(--leise); letter-spacing: .05em; }
  .wieder-zeitleiste b { font-size: 1.05rem; }
  .wieder-zeitleiste .pfeil { align-self: center; font-size: 1.4rem; color: var(--leise); }
  html.dunkel .ansicht { background: #1f2430; } html.dunkel .ansicht button { color: #9ca3af; }
  html.dunkel .ansicht button.an { background: #374151; color: #fff; }
  html.dunkel .empf-kopf, html.dunkel .empf-karte { background: #171b24; }
  html.dunkel .empf-balken, html.dunkel .empf-bild { background: #262b36; }
  html.dunkel .empf-gruende li > span, html.dunkel .wieder-zeitleiste > div:not(.pfeil) { background: #262b36; color: #d1d5db; }
  html.dunkel .empf-gruende li.plus > span { background: #052e16; color: #86efac; }
  html.dunkel .empf-gruende li.minus > span { background: #450a0a; color: #fca5a5; }
  html.dunkel .wieder-hinweis { background: #1e1b4b; color: #c7d2fe; }
  html.dunkel .gruen { color: #4ade80; } html.dunkel .rot { color: #f87171; }
  @media (max-width: 700px) { .ansicht, .empf { margin-left: 10px; margin-right: 10px; } .empf { grid-template-columns: 1fr; } }
  .knoepfe2 { display: flex; gap: 8px; margin-top: 6px; }
  .k3 { flex: 1; border: 1px solid #d1d5db; background: transparent; color: inherit; border-radius: 10px; padding: 7px 8px;
        font-size: .84rem; cursor: pointer; font-family: inherit; }
  .k3.an { background: #0f766e; border-color: #0f766e; color: #fff; }
  .preis-hinweis { display: inline-block; align-self: flex-start; font-size: .82rem; font-weight: 600; border-radius: 8px; padding: 3px 8px; }
  .preis-hinweis.runter { background: #dcfce7; color: #166534; }
  .preis-hinweis.hoch { background: #fee2e2; color: #991b1b; }
  .preis-hinweis.frisch { box-shadow: 0 0 0 2px currentColor inset; }
  .m-frisch { background: linear-gradient(135deg, #f59e0b, #d1091c); color: #fff; }
  .besuch-box { margin: 4px 20px 10px; padding: 10px 12px; border-radius: 14px; background: linear-gradient(135deg, #fff7ed, #fee2e2);
                border: 1px solid #fed7aa; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: .9rem; }
  .besuch-box[hidden] { display: none; }
  .besuch-box button { border: 0; border-radius: 999px; padding: 6px 12px; font-weight: 700; cursor: pointer; background: #fff; color: #111827;
                       box-shadow: 0 1px 4px rgba(0,0,0,.12); font-family: inherit; }
  .top-box { margin: 0 20px 14px; }
  .top-box > summary { cursor: pointer; font-weight: 800; padding: 6px 0; list-style: none; }
  .top-box > summary small { font-weight: 400; color: var(--leise); }
  .top-leiste { display: flex; gap: 10px; overflow-x: auto; padding: 4px 2px 10px; scroll-snap-type: x mandatory; }
  .top-karte { position: relative; flex: 0 0 170px; scroll-snap-align: start; border: 0; border-radius: 14px; overflow: hidden; padding: 0 0 8px;
               background: var(--karte, #fff); color: inherit; box-shadow: 0 4px 14px rgba(0,0,0,.12); cursor: pointer; text-align: left;
               display: flex; flex-direction: column; gap: 2px; font-family: inherit; }
  .top-karte img { width: 100%; height: 100px; object-fit: cover; background: #e5e7eb; }
  .top-karte b, .top-karte small { padding: 0 9px; }
  .top-karte small { color: var(--leise); font-size: .75rem; }
  .top-prozent { position: absolute; top: 6px; left: 6px; background: #16a34a; color: #fff; font-weight: 800; font-size: .8rem;
                 border-radius: 999px; padding: 2px 8px; }
  .vgl-leiste { position: fixed; left: 50%; transform: translateX(-50%); bottom: calc(14px + env(safe-area-inset-bottom)); z-index: 40;
                background: #111827; color: #fff; border-radius: 999px; padding: 8px 8px 8px 16px; display: flex; gap: 10px; align-items: center;
                box-shadow: 0 10px 30px rgba(0,0,0,.35); font-size: .92rem; white-space: nowrap; }
  .vgl-leiste[hidden] { display: none; }
  .vgl-leiste button { border: 0; border-radius: 999px; padding: 7px 14px; font-weight: 700; cursor: pointer; font-family: inherit; }
  .vgl-zeigen { background: var(--akzent, #d1091c); color: #fff; }
  .vgl-leeren { background: #374151; color: #fff; padding: 7px 10px !important; }
  .vgl-popup { position: fixed; inset: 0; z-index: 60; background: rgba(0,0,0,.6); display: flex; align-items: flex-start; justify-content: center;
               padding: 20px 8px; overflow: auto; }
  .vgl-popup[hidden] { display: none; }
  .vgl-fenster { position: relative; background: #fff; color: #111827; border-radius: 18px; padding: 16px 12px; max-width: 1100px; width: 100%; }
  .vgl-fenster h3 { margin: 0 0 10px 4px; }
  .vgl-tabelle { overflow-x: auto; }
  .vgl-tabelle table { border-collapse: collapse; width: 100%; font-size: .86rem; }
  .vgl-tabelle th { text-align: left; color: #6b7280; font-weight: 600; padding: 7px 8px; white-space: nowrap; position: sticky; left: 0; background: inherit; }
  .vgl-tabelle td { padding: 7px 8px; border-top: 1px solid #f0f1f4; min-width: 150px; vertical-align: top; }
  .vgl-tabelle tr:nth-child(even) { background: #fafafa; }
  .vgl-tabelle img { width: 100%; max-width: 220px; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 10px; }
  .vgl-titel { font-weight: 700; margin-top: 4px; }
  .vgl-ja { color: #15803d; font-weight: 800; text-align: center; font-size: 1.05rem; }
  .vgl-nein { color: #9ca3af; text-align: center; }
  .vgl-abschnitt { font-weight: 800; color: #111827; }
  .vgl-fazit { background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 12px; padding: 10px 12px; margin-bottom: 10px; font-size: .9rem; line-height: 1.45; }
  .vgl-fazit ul { margin: 6px 0 0; padding-left: 18px; }
  html.dunkel .vgl-fazit { background: #052e16; border-color: #14532d; }
  html.dunkel .vgl-abschnitt { color: #f3f4f6; }
  .vgl-best { background: #dcfce7; color: #166534; font-weight: 700; }
  .vgl-info { font-size: .8rem; color: #6b7280; margin: 8px 4px 0; }
  .vgl-tabelle .k1 { display: inline-block; padding: 7px 12px; border-radius: 9px; text-decoration: none; margin-bottom: 6px; }
  .meldung { position: fixed; left: 50%; top: 18px; transform: translate(-50%, -150%); z-index: 70; background: #111827; color: #fff;
             padding: 10px 16px; border-radius: 12px; font-size: .9rem; transition: transform .25s; box-shadow: 0 8px 24px rgba(0,0,0,.3); }
  .meldung.sichtbar { transform: translate(-50%, 0); }
  html.dunkel .k3 { border-color: #374151; }
  html.dunkel .preis-hinweis.runter { background: #052e16; color: #86efac; }
  html.dunkel .preis-hinweis.hoch { background: #450a0a; color: #fca5a5; }
  html.dunkel .besuch-box { background: linear-gradient(135deg, #2a1a0a, #2a0a0a); border-color: #7c2d12; }
  html.dunkel .besuch-box button { background: #1f2430; color: #f3f4f6; }
  html.dunkel .top-karte img { background: #1f2430; }
  html.dunkel .vgl-fenster { background: #171b24; color: #f3f4f6; }
  html.dunkel .vgl-tabelle tr:nth-child(even) { background: #1b2029; }
  html.dunkel .vgl-tabelle td { border-color: #262b36; }
  html.dunkel .vgl-best { background: #052e16; color: #86efac; }
  @media (max-width: 700px) { .besuch-box, .top-box { margin-left: 10px; margin-right: 10px; } .top-karte { flex-basis: 150px; } }
  .mehr-karten { grid-column: 1 / -1; display: block; width: 100%; margin: 6px 0 20px; padding: 14px; border-radius: 14px;
                 border: 1px dashed var(--linie, #d1d5db); background: transparent; color: inherit; font-size: .95rem; cursor: pointer; }
  /* Karten außerhalb des Bildschirms erst zeichnen, wenn sie gebraucht werden */
  .auto { content-visibility: auto; contain-intrinsic-size: auto 720px; }
  /* Dropdown mit Häkchen */
  .mw-feld { display: flex; flex-direction: column; gap: 3px; position: relative; }
  .mw-titel { font-size: .72rem; color: var(--leise); text-transform: uppercase; letter-spacing: .4px; font-weight: 400; }
  .mw-titel small { text-transform: none; letter-spacing: 0; }
  .mw { position: relative; }
  .mw > summary { list-style: none; cursor: pointer; padding: 8px 30px 8px 10px; border: 1px solid #d1d5db; border-radius: 8px;
                  background: #fff; font-size: .92rem; font-weight: 400; color: #111827; white-space: nowrap; overflow: hidden;
                  text-overflow: ellipsis; position: relative; min-height: 1.2em; }
  .mw > summary::-webkit-details-marker { display: none; }
  .mw > summary::after { content: "▾"; position: absolute; right: 10px; top: 50%; transform: translateY(-50%); color: #6b7280; }
  .mw[open] > summary { border-color: var(--akzent, #d1091c); }
  .mw.aktiv > summary { border-color: var(--akzent, #d1091c); font-weight: 600; }
  .mw-panel { position: absolute; z-index: 30; left: 0; top: calc(100% + 4px); min-width: 100%; width: max-content; max-width: min(340px, 92vw);
              background: #fff; border: 1px solid #e5e7eb; border-radius: 12px; box-shadow: 0 12px 32px rgba(0,0,0,.18); padding: 6px; }
  .mw-liste { max-height: 290px; overflow-y: auto; display: flex; flex-direction: column; }
  .mw-liste .chip { all: unset; display: flex; align-items: center; gap: 10px; padding: 9px 8px; border-radius: 8px; cursor: pointer;
                    font-size: .92rem; font-weight: 400; color: #111827; }
  .mw-liste .chip:hover { background: #f3f4f6; }
  .mw-liste .chip::before { content: ""; flex: none; width: 18px; height: 18px; border: 2px solid #9ca3af; border-radius: 5px; box-sizing: border-box; }
  .mw-liste .chip.an::before { content: "✓"; background: var(--akzent, #d1091c); border-color: var(--akzent, #d1091c); color: #fff;
                               font-size: 13px; font-weight: 800; line-height: 14px; text-align: center; }
  .mw-liste .chip small { margin-left: auto; color: #9ca3af; opacity: 1; }
  .mw-schnell { display: flex; flex-wrap: wrap; gap: 5px; padding: 4px 4px 8px; border-bottom: 1px solid #f0f1f4; margin-bottom: 4px; }
  .mw-schnell button { border: 1px solid #d1d5db; background: #f9fafb; border-radius: 999px; padding: 5px 10px; font-size: .8rem; cursor: pointer; color: inherit; }
  .mw-unbek { display: block; margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--linie, #ddd); font-size: 12px; opacity: .85; }
  .mw-unbek select { margin-top: 4px; width: 100%; }
  .mw-fertig { display: block; width: 100%; margin-top: 6px; border: 0; border-radius: 8px; padding: 9px; font-weight: 700;
               background: var(--akzent, #d1091c); color: #fff; cursor: pointer; font-size: .9rem; }
  @media (min-width: 701px) { .mw-fertig { display: none; } }
  html.dunkel .mw-titel { color: #9ca3af; }
  html.dunkel .mw > summary { background: #0f131a; color: #f3f4f6; border-color: #374151; }
  html.dunkel .mw-panel { background: #171b24; border-color: #2d3340; }
  html.dunkel .mw-liste .chip { color: #f3f4f6; }
  html.dunkel .mw-liste .chip:hover { background: #222836; }
  html.dunkel .mw-schnell { border-color: #2d3340; }
  .filter .mw-liste .chip, .filter .mw-liste .chip.an, html.dunkel .filter .mw-liste .chip, html.dunkel .filter .mw-liste .chip.an,
  .filter .mw-liste .chip.aus.an, html.dunkel .filter .mw-liste .chip.aus.an { background: transparent; border: 0; color: inherit; }
  .filter .mw-liste .chip:hover { background: #f3f4f6; }
  html.dunkel .filter .mw-liste .chip:hover { background: #222836; }
  html.dunkel .mw-schnell button { background: #1f2430; border-color: #374151; }
  #heimat-popup { position: fixed; inset: 0; z-index: 50; background: rgba(0,0,0,.55); backdrop-filter: blur(3px);
                  display: flex; align-items: flex-start; justify-content: center; padding: 60px 14px 14px; }
  #heimat-popup[hidden] { display: none; }
  .hp-fenster { position: relative; width: 100%; max-width: 440px; background: #fff; color: #111827; border-radius: 20px;
                padding: 20px 18px 18px; box-shadow: 0 20px 60px rgba(0,0,0,.35); max-height: calc(100vh - 80px); overflow: auto; }
  .hp-fenster h3 { margin: 0 0 6px; font-size: 1.2rem; }
  .hp-info { margin: 0 0 12px; font-size: .86rem; color: #4b5563; }
  .hp-zu { position: absolute; top: 10px; right: 10px; width: 36px; height: 36px; border-radius: 50%; border: 0;
           background: #f3f4f6; font-size: 1.05rem; cursor: pointer; color: inherit; }
  .hp-form { display: flex; gap: 8px; }
  .hp-form { flex-wrap: wrap; }
  .hp-form select { flex: 1 1 100%; font-size: 16px; padding: 10px 12px; border-radius: 12px; border: 1px solid #d1d5db; background: #fff; color: inherit; }
  html.dunkel .hp-form select { background: #0f131a; color: #f3f4f6; border-color: #374151; }
  .hp-form input { flex: 1; min-width: 0; font-size: 16px; padding: 11px 12px; border-radius: 12px; border: 1px solid #d1d5db; }
  .hp-form button, .hp-weg { border: 0; border-radius: 12px; padding: 11px 16px; font-weight: 700; font-size: 1rem;
                             background: var(--akzent, #d1091c); color: #fff; cursor: pointer; }
  .hp-status { margin: 10px 0 6px; font-size: .88rem; color: #4b5563; min-height: 1em; }
  .hp-liste { display: flex; flex-direction: column; gap: 6px; }
  .hp-liste button { text-align: left; padding: 11px 12px; border-radius: 12px; border: 1px solid #e5e7eb; background: #f9fafb;
                     font-size: .9rem; cursor: pointer; color: inherit; }
  .hp-liste button:hover { border-color: var(--akzent, #d1091c); }
  .hp-weg { margin-top: 14px; width: 100%; background: transparent; color: #6b7280; border: 1px solid #d1d5db; font-weight: 600; font-size: .9rem; }
  html.dunkel .hp-fenster { background: #171b24; color: #f3f4f6; }
  html.dunkel .hp-info, html.dunkel .hp-status { color: #9ca3af; }
  html.dunkel .hp-zu { background: #262b36; }
  html.dunkel .hp-form input { background: #0f131a; color: #f3f4f6; border-color: #374151; }
  html.dunkel .hp-liste button { background: #1f2430; border-color: #374151; }
  html.dunkel .hp-weg { color: #9ca3af; border-color: #374151; }
  header h1 small { display: block; font-size: .62em; letter-spacing: 1px; color: #c7cad1; font-weight: 700; margin-top: 2px; }
  html.dunkel .import summary, html.dunkel .import b { color: #bfdbfe; }
  html.dunkel .import td { border-bottom-color: #1e3a5f; }
  html.dunkel .profile .profil.an { background: var(--akzent); border-color: var(--akzent); color: #fff; }
  @media (max-width: 700px) { header::before, header::after { opacity: .45; } }

  @media (max-width: 700px) {
    header { padding: 16px 16px 30px; padding-top: max(16px, env(safe-area-inset-top)); }
    header h1 { font-size: 1.45rem; }
    header::before { right: 70px; } header::after { right: 96px; }
    .filter { margin: -18px 10px 0; padding: 12px 14px; }
    main { padding: 14px 10px 40px; gap: 16px; }
  }

  /* ===== Lesbarkeit: größere Schrift, mehr Kontrast, größere Tippflächen ===== */
  :root { --leise: #4b5563; }
  html.dunkel { --leise: #b6bec9; }
  body { font-size: 16px; line-height: 1.5; }
  .filter label, .fgrid label, .mw-titel { font-size: .8rem !important; text-transform: none !important; letter-spacing: 0 !important;
    font-weight: 600; color: var(--text) !important; opacity: .85; }
  .filter select, .filter input, .wunsch-form select, .wunsch-form input { font-size: 1rem !important; padding: 10px 11px !important; border-radius: 10px !important; }
  .chip { font-size: .9rem; padding: 8px 13px; }
  .fg-titel { font-size: .9rem; letter-spacing: .3px; }
  .inhalt { gap: 8px; padding: 14px 16px 16px; }
  .preis { font-size: 1.5rem; letter-spacing: -.3px; }
  .preis small { font-size: .85rem; }
  .titel { font-size: 1.02rem; line-height: 1.35; }
  .fakten { font-size: .93rem; color: var(--text); gap: 4px 14px; }
  .ort { font-size: .9rem; }
  .klein { font-size: .84rem; }
  details { font-size: .93rem; }
  details summary { padding: 4px 0; font-weight: 600; }
  details p { line-height: 1.55; }
  .zustand { font-size: .82rem; }
  .knoepfe a, .knoepfe2 button, .knoepfe2 a { min-height: 44px; font-size: .92rem; }
  .ansicht button { font-size: .92rem; padding: 10px 12px; white-space: nowrap; flex: none; }
  .ansicht { scrollbar-width: none; }
  .ansicht::-webkit-scrollbar { display: none; }
  .echt, .rep-hinweis, .selten { font-size: .85rem; }
  .verhandlung, .rep-box, .echt-box, .checkliste { font-size: .92rem; line-height: 1.55; }
  .info { font-size: .95rem; }
  .af { font-size: .88rem; padding: 7px 12px; }
  /* Z06-Paket-Knöpfe */
  .paket-wahl { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 6px; }
  .paket-wahl button { flex: 1 1 auto; border: 2px solid #fcd34d; background: #fff; color: #92400e; border-radius: 10px;
    padding: 10px 12px; font: inherit; font-weight: 700; font-size: .95rem; cursor: pointer; }
  .paket-wahl button.an { background: #92400e; border-color: #92400e; color: #fff; }
  .paket-info { margin: 0 0 8px; font-size: .82rem; color: #92400e; }
  html.dunkel .paket-wahl button { background: #1c1608; color: #fcd34d; border-color: #78590f; }
  html.dunkel .paket-wahl button.an { background: #fcd34d; color: #1c1608; }
  html.dunkel .paket-info { color: #fcd34d; }
  /* Zuletzt angesehen */
  .zuletzt { margin: 8px 20px 0; }
  .zuletzt > summary { font-weight: 700; color: var(--text); }
  .zuletzt-leiste { display: flex; gap: 10px; overflow-x: auto; padding: 8px 0 4px; }
  .zl-karte { flex: 0 0 140px; display: flex; flex-direction: column; text-align: left; background: var(--karte); border: 1px solid var(--linie);
    border-radius: 10px; padding: 0 0 8px; overflow: hidden; cursor: pointer; font: inherit; color: inherit; }
  .zl-karte img, .zl-karte .wo-ohne { width: 100%; height: 90px; object-fit: cover; border-radius: 0; }
  .zl-preis { font-weight: 800; padding: 6px 8px 0; font-size: .95rem; }
  .zl-titel { padding: 0 8px; font-size: .8rem; color: var(--leise); }
  .zl-weg { padding: 2px 8px 0; font-size: .75rem; color: var(--akzent); font-weight: 700; }
  /* ===== Einheitliche Auto-Karte ===== */
  .k-kopf { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
  .k-kopf .preis small { display: block; margin: 0; }
  .k-markt { flex: none; display: flex; flex-direction: column; align-items: center; border-radius: 10px; padding: 4px 9px;
    font-weight: 800; font-size: 1rem; line-height: 1.15; }
  .k-markt small { font-size: .66rem; font-weight: 600; opacity: .85; }
  .k-markt.top { background: #15803d; color: #fff; } .k-markt.gut { background: #dcfce7; color: #166534; }
  .k-markt.fair { background: #f1f5f9; color: #475569; } .k-markt.teuer { background: #fee2e2; color: #991b1b; }
  .k-fertig { font-size: .9rem; margin-top: -4px; }
  .titel { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .k-fakten { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: var(--linie); border-radius: 10px; overflow: hidden; }
  .k-fakten span { background: var(--bg); padding: 6px 4px; text-align: center; display: flex; flex-direction: column; min-width: 0; }
  .k-fakten small { font-size: .68rem; color: var(--leise); }
  .k-fakten b { font-size: .9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .auto .ort { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .hinweise { display: flex; flex-wrap: wrap; gap: 5px; }
  .hinweise > * { margin: 0 !important; font-size: .78rem !important; font-weight: 600; padding: 3px 9px !important; border-radius: 999px !important;
    line-height: 1.35; display: inline-block !important; max-width: 100%; }
  .hinweise > :not(.zustand):not(.preis-hinweis):not(.echt):not(.k-markt) { background: #f1f5f9; color: #334155; }
  .hinweise .preis-hinweis.runter { background: #dcfce7; color: #166534; } .hinweise .preis-hinweis.hoch { background: #ffedd5; color: #9a3412; }
  .hinweise .rep-hinweis { background: #fff7ed !important; color: #b45309 !important; }
  .hinweise .selten { background: #f5f3ff !important; color: #6d28d9 !important; }
  .hinweise .wieder-hinweis { white-space: normal; }
  .ausst { display: flex; flex-wrap: wrap; gap: 4px; }
  .ausst span { font-size: .78rem; padding: 2px 8px; border-radius: 6px; background: #eff6ff; color: #1e40af; }
  .ausst span.mehr { background: transparent; color: var(--leise); }
  .k-details > summary { color: var(--text); padding: 8px 0 2px; }
  .k-details > summary .klein { font-weight: 400; display: block; }
  .k-text { font-size: .88rem; color: var(--leise); }
  .zeiten { display: flex; flex-wrap: wrap; gap: 2px 12px; font-size: .8rem; color: var(--leise); }
  html.dunkel .k-fakten span { background: #0f141d; }
  html.dunkel .k-markt.gut { background: #052e16; color: #86efac; } html.dunkel .k-markt.fair { background: #1e293b; color: #cbd5e1; }
  html.dunkel .k-markt.teuer { background: #450a0a; color: #fca5a5; }
  html.dunkel .hinweise > :not(.zustand):not(.preis-hinweis):not(.echt) { background: #1e293b; color: #cbd5e1; }
  html.dunkel .hinweise .preis-hinweis.runter { background: #052e16; color: #86efac; }
  html.dunkel .hinweise .rep-hinweis { background: #431407 !important; color: #fdba74 !important; }
  html.dunkel .hinweise .selten { background: #2e1065 !important; color: #c4b5fd !important; }
  html.dunkel .ausst span { background: #172554; color: #93c5fd; }
  @media (max-width: 700px) { .zuletzt { margin: 8px 10px 0; } .inhalt { padding: 12px 14px 14px; } }

.ue-hin { display:block; font-size:.85em; font-weight:600; color:#2563eb; margin-bottom:.35em; }
details.orig { margin-top:.4em; }
details.orig > summary { cursor:pointer; color:#2563eb; font-size:.9em; }

.smart-hinweis { background: #ede9fe; color: #5b21b6; border: 1px solid #c4b5fd; border-radius: 999px; padding: 2px 9px; font-weight: 700; font-size: .85em; }
html.dunkel .smart-hinweis { background: #2e1065; color: #ddd6fe; border-color: #6d28d9; }
.weg-grund { position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%); z-index: 80; background: #111827; color: #fff;
  border-radius: 14px; padding: 12px 14px; width: min(560px, 94vw); box-shadow: 0 10px 30px rgba(0,0,0,.35); font-size: 1rem; }
.weg-grund small { color: #9ca3af; display: block; margin: 2px 0 8px; }
.weg-grund div { display: flex; flex-wrap: wrap; gap: 6px; }
.weg-grund button, .weg-gruende button { border: 1px solid #4b5563; background: #1f2937; color: #fff; border-radius: 999px; padding: 8px 12px; font-size: .95rem; cursor: pointer; }
.weg-grund button.leise { background: transparent; color: #9ca3af; }
.weg-gruende { display: flex; flex-wrap: wrap; gap: 4px; margin: 6px 0; font-size: .85rem; align-items: center; }
.weg-gruende button { background: #f3f4f6; color: #111827; border-color: #d1d5db; padding: 4px 9px; font-size: .8rem; }
.weg-gruende button.an { background: #7c3aed; color: #fff; border-color: #7c3aed; }
.smart-box { background: #f5f3ff; border: 1px solid #c4b5fd; border-radius: 12px; padding: 10px 14px; margin: 10px 0; color: #3b0764; }
html.dunkel .smart-box { background: #1e1b4b; color: #e9d5ff; border-color: #6d28d9; }
</style>
<style>
/* =====================================================================
   Carpark-Design 2027 – hell & klar (angelehnt an große Autobörsen):
   Marineblau für Kopf/Text, Orange für Aktionen, weiße Karten, sanfte Animationen
   ===================================================================== */
:root { --navy: #0d1b2e; --navy2: #16304f; --orange: #ff6a13; --orange2: #ff8a3d; --blau: #1f6feb;
        --akzent: #ff6a13; --akzent-dunkel: #d9530a; --akzent-hell: #fff1e8;
        --bg: #f3f5f8; --karte: #fff; --text: #14213a; --leise: #64748b; --linie: #e3e8ef;
        --schatten: 0 1px 2px rgba(13,27,46,.05), 0 6px 20px rgba(13,27,46,.07);
        --kopf-schrift: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
html { -webkit-tap-highlight-color: transparent; }
button, a, summary, label, .chip, .auto, select { touch-action: manipulation; }
body { background: var(--bg); color: var(--text); }

/* ---- Kopf ---- */
header { background: linear-gradient(135deg, var(--navy) 0%, var(--navy2) 100%) !important; color: #fff;
         padding: 16px 20px 18px; padding-top: max(16px, env(safe-area-inset-top)); overflow: visible; }
header::before, header::after { display: none !important; }
header h1 { font-family: var(--kopf-schrift); text-transform: none; letter-spacing: -.3px; font-weight: 800;
            font-size: 1.5rem; margin: 0 0 2px; padding-right: 56px; }
header h1::after { display: none; }
header h1 small { font-weight: 500; opacity: .7; font-size: .8rem; display: block; margin-top: 2px; }
header p { color: #b9c6d8; margin: 6px 0 0; font-size: .85rem; }
.logo-zeile { display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: .8rem; letter-spacing: 1.5px;
              text-transform: uppercase; color: var(--orange2); margin-bottom: 6px; }
.logo-zeile::before { content: ""; width: 10px; height: 10px; border-radius: 3px; background: var(--orange);
                      box-shadow: 0 0 0 4px rgba(255,106,19,.25); animation: puls 2.4s ease-in-out infinite; }
.dunkel-knopf { background: rgba(255,255,255,.1) !important; border: 1px solid rgba(255,255,255,.18) !important; }

/* Fahrzeugauswahl nach Marken */
.profile { display: flex !important; flex-direction: column; gap: 8px; margin: 12px 0 4px !important; }
.marken-reihe { display: flex; align-items: center; gap: 6px; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; min-width: 0; max-width: 100%; }
/* Handy: nichts darf die Seite breiter als den Bildschirm machen */
.profile { min-width: 0; max-width: 100%; }
header, header > * { min-width: 0; max-width: 100%; }
html, body { overflow-x: hidden; }
.marken-reihe::-webkit-scrollbar { display: none; }
.marken-tabs { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; }
.marke-tab { font: inherit; font-weight: 800; font-size: .95rem; padding: 10px 6px; border-radius: 14px; cursor: pointer;
             background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.14); color: #e6edf7;
             display: flex; flex-direction: column; align-items: center; gap: 2px; white-space: nowrap; min-width: 0;
             transition: background .2s, transform .15s; }
.marke-tab small { font-size: .72rem; font-weight: 600; opacity: .75; }
.marke-tab.an { background: linear-gradient(135deg, var(--orange), var(--orange2)); border-color: transparent; color: #fff;
                box-shadow: 0 6px 18px rgba(255,106,19,.35); }
.marke-tab.an small { opacity: .95; }
.marke-tab:active { transform: scale(.96); }
.modell-reihe { padding-top: 2px; }
.waechter { margin-top: 6px; font-size: .8rem; color: #b9c6d8; }
.waechter summary { cursor: pointer; display: inline-block; padding: 3px 10px; border-radius: 999px; background: rgba(255,255,255,.08);
                    border: 1px solid rgba(255,255,255,.14); }
.waechter[open] #waechter-liste { margin-top: 8px; max-height: 260px; overflow-y: auto; background: rgba(0,0,0,.25);
                                  border-radius: 10px; padding: 8px 10px; }
.w-zeile { padding: 3px 0; border-bottom: 1px solid rgba(255,255,255,.06); line-height: 1.35; }
.w-zeile a { color: #93c5fd; }
.w-verschoben b { color: #fbbf24; } .w-entfernt b { color: #f87171; } .w-korrigiert b { color: #60a5fa; } .w-pruefen b { color: #a3a3a3; }
@media (max-width: 480px) {
  .marke-tab { font-size: .84rem; padding: 9px 2px; border-radius: 12px; }
  .marke-symbol { display: none; }
}
.marken-name { flex: 0 0 74px; font-size: .72rem; font-weight: 700; letter-spacing: 1px; text-transform: uppercase; color: #8ea3bf; }
.profile .profil { flex: 0 0 auto; font-family: inherit !important; text-transform: none !important; letter-spacing: 0 !important;
                   font-weight: 600 !important; font-size: .86rem !important; padding: 7px 13px !important; border-radius: 999px !important;
                   background: rgba(255,255,255,.08) !important; border: 1px solid rgba(255,255,255,.14) !important; color: #e6edf7 !important;
                   cursor: pointer; transition: background .2s, transform .15s, box-shadow .2s; white-space: nowrap; }
.profile .profil:active { transform: scale(.96); }
.profile .profil.an { background: #fff !important; color: var(--navy) !important; border-color: #fff !important;
                      box-shadow: 0 4px 14px rgba(0,0,0,.25) !important; }
.profile .profil small { background: rgba(255,255,255,.14) !important; color: inherit; border-radius: 999px; padding: 1px 7px; margin-left: 5px; font-size: .74rem; }
.profile .profil.an small { background: var(--orange) !important; color: #fff; }

/* Große Aktions-Knöpfe: Neu laden, Teile-Finder, mobile.de */
.aktionen-leiste { display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0 2px; }
.aktion { display: inline-flex; align-items: center; gap: 8px; padding: 10px 16px; border-radius: 12px; font: inherit;
          font-weight: 700; font-size: .95rem; text-decoration: none !important; cursor: pointer; border: 0;
          transition: transform .15s ease, box-shadow .2s ease, background .2s; }
.aktion:active { transform: scale(.97); }
.aktion.haupt { background: linear-gradient(135deg, var(--orange), var(--orange2)); color: #fff !important;
                box-shadow: 0 6px 18px rgba(255,106,19,.45); }
.aktion.teile { background: #fff; color: var(--navy) !important; box-shadow: 0 6px 18px rgba(0,0,0,.2); position: relative; }
.aktion.teile .neu-schild { background: var(--orange); color: #fff; font-size: .68rem; padding: 2px 7px; border-radius: 999px;
                            letter-spacing: .5px; animation: puls 2.4s ease-in-out infinite; }
.aktion.leise { background: rgba(255,255,255,.1); color: #fff !important; border: 1px solid rgba(255,255,255,.2); }
.aktion.dreht .ik { display: inline-block; animation: drehen .8s linear infinite; }
@media (hover: hover) { .aktion.haupt:hover { box-shadow: 0 8px 24px rgba(255,106,19,.6); transform: translateY(-1px); }
                        .aktion.teile:hover { transform: translateY(-1px); } }
.heimat-zeile button, .neu-laden { background: rgba(255,255,255,.1) !important; border: 1px solid rgba(255,255,255,.2) !important; color: #fff !important; }

/* ---- Ansichten: Reiterleiste klebt oben ---- */
.ansicht { position: sticky; top: 0; z-index: 30; margin: 0 !important; border-radius: 0 !important; padding: 6px 12px !important;
           background: #fff !important;
           border-bottom: 1px solid var(--linie); gap: 2px !important; overflow-x: auto; overflow-y: visible; scrollbar-width: none; }
.ansicht::-webkit-scrollbar { display: none; }
.ansicht > button, .mehr-ansicht > summary { flex: 0 0 auto !important; position: relative; background: transparent !important; box-shadow: none !important;
           color: var(--leise) !important; font-weight: 650; font-size: .92rem; padding: 10px 12px !important; border-radius: 10px; }
.ansicht > button::after, .mehr-ansicht > summary::after { content: ""; position: absolute; left: 12px; right: 12px; bottom: 2px; height: 3px;
           border-radius: 3px; background: var(--orange); transform: scaleX(0); transition: transform .25s ease; }
.ansicht > button.an, .mehr-ansicht.an > summary { color: var(--navy) !important; }
.ansicht > button.an::after, .mehr-ansicht.an > summary::after { transform: scaleX(1); }
.ansicht > button:active { background: #eef2f7 !important; }
.mehr-ansicht { position: static; flex: 0 0 auto; }
.mehr-ansicht > summary { list-style: none; cursor: pointer; white-space: nowrap; }
.mehr-ansicht > summary::-webkit-details-marker { display: none; }
.mehr-menue { position: fixed; right: 12px; top: auto; margin-top: 6px; z-index: 40; background: #fff; border: 1px solid var(--linie);
              border-radius: 14px; box-shadow: 0 16px 40px rgba(13,27,46,.18); padding: 6px; display: flex; flex-direction: column; min-width: 210px;
              animation: aufklappen .18s ease; }
.mehr-menue button { text-align: left; border: 0; background: transparent; padding: 11px 12px; border-radius: 9px; font: inherit;
                     font-weight: 600; color: var(--text); cursor: pointer; }
.mehr-menue button:hover, .mehr-menue button.an { background: #f1f5f9; }
.mehr-menue button.an { color: var(--orange); }

/* ---- Filter ---- */
.filter { margin: 14px 14px 0 !important; border-radius: 16px !important; border: 1px solid var(--linie) !important;
          box-shadow: var(--schatten) !important; background: var(--karte) !important; }
.filter select, .filter input { border-radius: 10px !important; border: 1px solid #d5dde8 !important; background: #fff; min-height: 40px; }
.filter select:focus, .filter input:focus { outline: 3px solid rgba(31,111,235,.18) !important; border-color: var(--blau) !important; }
.fg-titel { color: var(--navy); }
.chip { border-radius: 999px !important; transition: background .15s, color .15s, transform .12s; }
.chip:active { transform: scale(.95); }
.chip.an { background: var(--navy) !important; border-color: var(--navy) !important; color: #fff !important; }
.filter-knopf { font-family: inherit !important; text-transform: none !important; letter-spacing: 0 !important;
                background: var(--navy) !important; color: #fff !important; border: 0 !important; border-radius: 12px !important; padding: 12px !important; }

/* ---- Karten ---- */
.auto { border-radius: 16px !important; border: 1px solid var(--linie) !important; box-shadow: var(--schatten) !important;
        animation: einblenden .4s ease both; }
.auto:nth-child(2) { animation-delay: .04s; } .auto:nth-child(3) { animation-delay: .08s; } .auto:nth-child(4) { animation-delay: .12s; }
.auto:nth-child(5) { animation-delay: .16s; } .auto:nth-child(6) { animation-delay: .2s; } .auto:nth-child(n+7) { animation-delay: .24s; }
@media (hover: hover) { .auto:hover { transform: translateY(-3px); box-shadow: 0 4px 8px rgba(13,27,46,.06), 0 18px 40px rgba(13,27,46,.14) !important; } }
.preis { font-family: var(--kopf-schrift) !important; color: var(--navy); font-size: 1.55rem !important; letter-spacing: -.3px !important; }
.fakten > span { background: #f1f4f8 !important; color: #334155; }
.m-neu { background: linear-gradient(135deg, var(--orange), var(--orange2)) !important; }
.k1 { background: linear-gradient(135deg, var(--orange), var(--orange2)) !important; box-shadow: 0 4px 14px rgba(255,106,19,.35) !important; border: 0; }
.k2 { background: #eef2f7 !important; color: var(--navy) !important; }
.reiter.an { box-shadow: 0 -3px 0 var(--orange) inset !important; }
.mehr-karten { background: var(--navy) !important; color: #fff !important; border-radius: 12px !important; border: 0 !important; }
.empf-kopf, .suchlinks, .d-fenster { border-radius: 16px !important; }
.suchlinks a { border-radius: 10px; }
.stern.an { background: var(--orange) !important; }

/* Lade-Schleier beim Fahrzeugwechsel */
.lade-schleier { position: fixed; inset: 0; z-index: 9999; background: rgba(243,245,248,.75); backdrop-filter: blur(4px);
                 display: flex; align-items: center; justify-content: center; animation: einblenden .2s ease; }
.lade-schleier::after { content: ""; width: 44px; height: 44px; border-radius: 50%; border: 4px solid #d5dde8;
                        border-top-color: var(--orange); animation: drehen .7s linear infinite; }
.leer-merk { text-align: center; padding: 40px 20px; color: var(--leise); grid-column: 1 / -1; }

@keyframes einblenden { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes aufklappen { from { opacity: 0; transform: translateY(-6px) scale(.98); } to { opacity: 1; transform: none; } }
@keyframes drehen { to { transform: rotate(360deg); } }
@keyframes puls { 0%, 100% { opacity: 1; } 50% { opacity: .55; } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }

/* ---- Dunkel ---- */
html.dunkel { --bg: #0b1220; --karte: #121b2c; --text: #e6edf7; --leise: #94a3b8; --linie: #1f2b40; }
html.dunkel body { background: var(--bg) !important; }
html.dunkel header { background: linear-gradient(135deg, #060b14, #0f1d33) !important; }
html.dunkel .ansicht { background: #0b1220 !important; }
html.dunkel .ansicht > button.an, html.dunkel .mehr-ansicht.an > summary { color: #fff !important; }
html.dunkel .mehr-menue { background: #121b2c; }
html.dunkel .mehr-menue button { color: #e6edf7; } html.dunkel .mehr-menue button:hover { background: #1a2740; }
html.dunkel .filter select, html.dunkel .filter input { background: #0f1828 !important; border-color: #2a3a55 !important; color: #e6edf7; }
html.dunkel .chip.an { background: var(--orange) !important; border-color: var(--orange) !important; }
html.dunkel .preis, html.dunkel .fg-titel { color: #fff; }
html.dunkel .fakten > span { background: #1a2740 !important; color: #cbd5e1; }
html.dunkel .k2 { background: #1a2740 !important; color: #e6edf7 !important; }
html.dunkel .lade-schleier { background: rgba(11,18,32,.75); }
html.dunkel .aktion.teile { background: #e6edf7; }

@media (max-width: 700px) {
  header { padding: 12px 14px 14px; }
  header h1 { font-size: 1.25rem; }
  .marken-name { flex-basis: 62px; font-size: .66rem; }
  .aktion { padding: 9px 12px; font-size: .88rem; }
  .aktionen-leiste { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
  .filter { margin: 10px 10px 0 !important; }
}

/* ---- Aufbau wie bei großen Autobörsen: Filter links, Treffer rechts (Computer) / Filter-Fenster (Handy) ---- */
.filter-fertig { display: none; }
/* Aufklapplisten dürfen nie abgeschnitten werden */
.mw-panel { max-width: min(340px, calc(100vw - 24px)); }
.mw-panel.rechts { left: auto !important; right: 0; }
@media (max-width: 700px) {
  /* Handy: Liste klappt direkt unter dem Feld in voller Breite auf (statt zu schweben und abgeschnitten zu werden) */
  .mw-panel { position: static !important; width: 100% !important; max-width: none !important; min-width: 0 !important;
              margin-top: 4px; box-shadow: none !important; }
  .filter .fgrid > * , .filter .mw-feld, .filter label { min-width: 0; }
  .filter select, .filter input, .mw > summary { max-width: 100%; }
  /* geöffnete Liste nimmt die ganze Zeile ein */
  .filter .fgrid > :has(details.mw[open]), .filter .mw-feld:has(details[open]) { grid-column: 1 / -1; }
  .filter select { font-size: .88rem; text-overflow: ellipsis; }
}
/* Computer: Filter OBEN über den Treffern in voller Breite (nicht mehr als schmale Seitenspalte) */
@media (min-width: 1100px) {
  .layout > .filter { margin: 18px 22px 0 !important; }
  .layout > .filter .fgrid { grid-template-columns: repeat(4, minmax(0, 1fr)) !important; }
  .layout > .filter .breit { grid-column: span 2; }
}
[hidden] { display: none !important; }
@media (max-width: 700px) {
  html.filter-offen, html.filter-offen body { overflow: hidden; }
  .filter:not(.zu) { position: fixed !important; inset: 0; z-index: 1000; margin: 0 !important; border-radius: 0 !important;
                     overflow-y: auto; overscroll-behavior: contain; padding: 0 14px 96px !important; animation: hochfahren .25s ease;
                     align-content: flex-start; align-items: flex-start; }
  .filter:not(.zu) > .filter-knopf { position: sticky; top: 0; z-index: 2; margin: 0 -14px 10px; width: calc(100% + 28px);
                                     border-radius: 0 !important; padding-top: max(12px, env(safe-area-inset-top)) !important; }
  .filter:not(.zu) .filter-fertig { display: block; position: fixed; left: 12px; right: 12px; bottom: max(12px, env(safe-area-inset-bottom));
                    z-index: 3; padding: 15px; border: 0; border-radius: 14px; font: inherit; font-weight: 800; font-size: 1.05rem;
                    color: #fff; background: linear-gradient(135deg, var(--orange), var(--orange2)); box-shadow: 0 10px 30px rgba(255,106,19,.45); }
}
@keyframes hochfahren { from { transform: translateY(30px); } to { transform: none; } }
/* Hintergrundbild je Reiter */
html header.mit-bild, html.dunkel header.mit-bild { position: relative; background:
    linear-gradient(180deg, rgba(8,11,18,.45) 0%, rgba(8,11,18,.12) 30%, rgba(8,11,18,.35) 62%, rgba(8,11,18,.94) 100%),
    var(--hero) var(--hero-pos, center 60%) / cover no-repeat, #0b0f18 !important; padding-bottom: 30px !important; min-height: 330px; }
header.mit-bild h1 { font-size: 2rem; text-shadow: 0 2px 18px rgba(0,0,0,.6); }
header.mit-bild .kopf-klein, header.mit-bild h1 small { text-shadow: 0 1px 6px rgba(0,0,0,.8); }
.hero-quelle { position: absolute; right: 10px; bottom: 6px; font-size: .62rem; color: rgba(255,255,255,.55) !important;
  text-decoration: none; max-width: 60%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hero-quelle:hover { color: #fff !important; }
@media (max-width: 700px) { header.mit-bild { min-height: 300px; } header.mit-bild h1 { font-size: 1.6rem; } }
.cherry-link { position: absolute; top: max(12px, env(safe-area-inset-top)); right: 64px; display: inline-flex; align-items: center; gap: 4px;
  padding: 8px 14px; border-radius: 999px; text-decoration: none; font-size: .85rem; color: #fff !important; white-space: nowrap;
  background: linear-gradient(135deg, #be123c, #e11d48); box-shadow: 0 4px 14px rgba(225,29,72,.35); z-index: 2; }
.cherry-link:hover { filter: brightness(1.1); }
.cherry-link span { opacity: .9; }
@media (max-width: 700px) { .cherry-link { padding: 5px 9px !important; font-size: .85rem !important; right: 58px; gap: 2px; }
  .cherry-link b, .cherry-link span { display: none !important; } }
/* ===== Aufgeräumt (Dez. 2026): weniger auf einmal ===== */
.kopf-klein { display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: center; font-size: .8rem; opacity: .8; margin: 6px 0 0; }
.kopf-klein .heimat-zeile { margin: 0; display: inline-flex; gap: 6px; align-items: center; }
.kopf-klein #heimat-knopf { font-size: .75rem; padding: 2px 8px; }
.waechter { margin-top: 6px !important; font-size: .78rem; }
.mehr-menue[hidden] { display: none !important; }
.mehr-menue hr { border: 0; border-top: 1px solid var(--linie, #e5e7eb); margin: 4px 6px; }
.mehr-menue a { display: block; text-decoration: none; color: inherit; padding: 11px 12px; border-radius: 9px; font: inherit; }
.mehr-menue a:hover { background: #f1f5f9; }
html.dunkel .mehr-menue a:hover { background: #222838; }
/* Karten in der Liste: nur das Wichtigste – alles andere steht in der Detailansicht */
#liste .gebot-stand, #liste .inhalt > .art, #liste .m-gesehen, #liste .m-gebot,
#liste .rep-hinweis, #liste .klima, #liste .selten, #liste .mk-kurz, #liste .echt.info, #liste .wieder-hinweis,
#liste .ausst, #liste .k-details > summary .klein, #liste .zeiten { display: none !important; }
#liste .k-fertig { font-size: .84rem; margin-top: 2px; }
#liste .k-details > summary { font-size: .85rem; opacity: .8; }
#liste .knoepfe2 { display: flex; gap: 6px; margin-top: 6px; }
#liste .knoepfe2 .k3 { flex: 1; min-height: 0; padding: 6px 4px; font-size: .78rem; line-height: 1.2; }
#liste .knoepfe2 .k3-weg { flex: 0 0 44px; }
@media (min-width: 701px) {
  /* Filter zugeklappt: nur Suche, Sortierung, Preis und „Alle Filter“ in einer Zeile */
  .filter .filter-knopf { display: block; font: inherit; font-weight: 700; padding: 10px 16px; border-radius: 10px;
    border: 1px solid var(--linie, #d1d5db); background: transparent; color: inherit; cursor: pointer; white-space: nowrap; }
  .filter.zu { display: flex !important; gap: 12px; align-items: end; padding: 12px 16px !important; }
  .filter.zu .filter-knopf { order: 3; }
  .filter:not(.zu) .filter-knopf { margin: 0 0 8px auto; padding: 6px 12px; font-weight: 600; }
  .filter.zu > :not(.filter-knopf):not(.fgruppe) { display: none !important; }
  .filter.zu > .fgruppe ~ .fgruppe { display: none !important; }
  .filter.zu > .fgruppe { flex: 1; margin: 0 !important; padding: 0 !important; border: 0 !important; background: none !important; }
  .filter.zu > .fgruppe > .fg-titel { display: none; }
  .filter.zu > .fgruppe > .fgrid { display: grid !important; grid-template-columns: 2fr 1.4fr 1fr; gap: 12px; }
  .filter.zu > .fgruppe > .fgrid > * { display: none !important; }
  .filter.zu > .fgruppe > .fgrid > label:has(#f-suche), .filter.zu > .fgruppe > .fgrid > label:has(#f-sort),
  .filter.zu > .fgruppe > .fgrid > label:has(#f-pmax) { display: grid !important; grid-column: auto !important; }
}
</style>
<script>
// Dunkelmodus sofort setzen (bevor die Seite gezeichnet wird) – gemerkt im Browser,
// sonst wie am Handy eingestellt (iPhone: Einstellungen → Anzeige → Dunkel)
try {
  const d = localStorage.getItem("c5-dunkel");
  if (d === "1" || (d === null && matchMedia("(prefers-color-scheme: dark)").matches))
    document.documentElement.classList.add("dunkel");
} catch (e) {}
</script>
</head>
<body>
<header>
<button type="button" class="dunkel-knopf" id="dunkel-knopf" title="Hell / Dunkel umschalten"
  onclick="const an = document.documentElement.classList.toggle('dunkel'); try { localStorage.setItem('c5-dunkel', an ? '1' : '0'); } catch (e) {} this.textContent = an ? '☀️' : '🌙';">🌙</button>
<script>try { if (document.documentElement.classList.contains("dunkel")) document.getElementById("dunkel-knopf").textContent = "☀️"; } catch (e) {}</script>
  <div class="logo-zeile">Carpark · Autosuche</div>
  <a class="cherry-link" href="https://cherrydetailing.de" target="_blank" rel="noopener" title="Fahrzeugaufbereitung – Cherry Detailing">🍒 <b>Fahrzeugaufbereitung</b><span> · Cherry Detailing</span> ↗</a>
  <h1 id="titel">Corvette – alle Angebote</h1>
  <nav class="profile" id="profile"></nav>
  <div class="kopf-klein">
    <span>🕒 __STAND__<span id="naechste" hidden></span> · <span id="gesamt"></span></span>
    <span class="heimat-zeile"><span id="heimat-text"></span> <button type="button" id="heimat-knopf"></button></span>
  </div>
  <details class="waechter" id="waechter" hidden><summary id="waechter-kopf"></summary><div id="waechter-liste"></div></details>
</header>

<nav class="ansicht" id="ansicht">
  <button type="button" data-ansicht="liste" class="an">🚗 Alle Angebote</button>
  <button type="button" data-ansicht="empf">🏆 Empfehlungen</button>
  <button type="button" data-ansicht="merk">⭐ Merkliste <span id="merk-zahl"></span></button>
  <button type="button" data-ansicht="wunsch">🎯 Wunschauto <span id="wunsch-zahl"></span></button>
  <button type="button" data-ansicht="wieder">🔁 Wieder da <span id="wieder-zahl"></span></button>
  <details class="mehr-ansicht" id="mehr-ansicht"><summary>⋯ Mehr</summary>
    <div class="mehr-menue">
      <button type="button" data-ansicht="woche">📅 Woche</button>
      <button type="button" data-ansicht="markt">📈 Markt &amp; Preise</button>
      <button type="button" data-ansicht="karte">🗺 Karte</button>
      <button type="button" data-ansicht="weg">🚫 Ausgeblendet <span id="weg-zahl"></span></button>
      <hr>
      <a href="teile.html" id="teile-link">🔧 Teile-Finder</a>
      <a href="mobilede.html" title="mobile.de-Autos per Lesezeichen übernehmen">📥 mobile.de übernehmen</a>
      <button type="button" id="neu-laden-knopf">🔄 Neu laden</button>
    </div></details>
</nav>

<div class="layout">
<div class="filter zu" id="filter">
  <button class="filter-knopf" id="filter-knopf">⚙️ Filter &amp; Sortierung</button>
  <div class="z06-box" id="z06-box" hidden>
    <h3 class="fg-titel">🏁 Z06-Ausstattung</h3>
    <div class="paket-wahl" id="paket-wahl" role="group" aria-label="Ausstattungspaket">
      <button type="button" data-paket="ohne1">Kein 1LZ</button>
      <button type="button" data-paket="2plus">2LZ + 3LZ</button>
      <button type="button" data-paket="3">nur 3LZ</button>
      <button type="button" data-paket="">alle (auch 1LZ)</button>
    </div>
    <p class="paket-info">1LZ = Basis ohne Head-up, Navi, Sitzlüftung. „Kein 1LZ“ blendet auch Autos aus, bei denen das Paket unklar ist
      und weder Head-up noch Navi erkannt wurden.</p>
    <select id="f-paket" hidden>
      <option value="ohne1" selected>Kein 1LZ</option>
      <option value="2plus">2LZ + 3LZ</option>
      <option value="3">nur 3LZ</option>
      <option value="">alle (auch 1LZ)</option>
    </select>
    <label class="halb">Ausstattungs-Punkte ab<input class="zahl" type="number" id="f-punkte" min="0" step="1" placeholder="egal"></label>
    <div class="z06-chips" id="z06-chips"></div>
  </div>

  <section class="fgruppe">
    <h3 class="fg-titel">⭐ Die wichtigsten</h3>
    <div class="fgrid">
      <label class="breit">Suche<input type="search" id="f-suche" placeholder="z. B. Z51, rot, Texas, VIN …"></label>
      <label class="breit">Sortierung
        <select id="f-sort">
          <option value="preis-auf">Preis: niedrigster zuerst</option>
          <option value="dp-auf">Preis fertig in DE (inkl. Import): niedrigster zuerst</option>
          <option value="deal">Schnäppchen: größte Ersparnis zuerst</option>
          <option value="preis-ab">Preis: höchster zuerst</option>
          <option value="jahr-ab">Baujahr: neuestes zuerst</option>
          <option value="jahr-auf">Baujahr: ältestes zuerst</option>
          <option value="km-auf">Kilometer: wenigste zuerst</option>
          <option value="nah">Entfernung: nächstes zuerst</option>
          <option value="ausst">Ausstattung: beste zuerst (Z06)</option>
          <option value="neu">Neueste Funde zuerst</option>
          <option value="online-neu">Zuletzt online gegangen zuerst</option>
          <option value="ende">Auktionen: endet zuerst</option>
        </select></label>
      <label>Preis bis (€)<input class="zahl" type="number" id="f-pmax" min="0" step="1000" placeholder="egal"></label>
      <label>km bis<input class="zahl" type="number" id="f-kmmax" min="0" step="10000" placeholder="egal"></label>
      <label>Baujahr von<select id="f-jvon"></select></label>
      <label>Baujahr bis<select id="f-jbis"></select></label>
      <div class="mw-feld" id="getriebe-box-feld"><span class="mw-titel">Getriebe</span>
        <details class="mw" id="getriebe-box"><summary><span id="getriebe-text">Alle</span></summary>
          <div class="mw-panel"><div class="mw-liste" id="f-getriebe"></div><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div>
      <div class="mw-feld" id="var-box-feld"><span class="mw-titel">Variante</span>
        <details class="mw" id="var-box"><summary><span id="var-text">Alle Varianten</span></summary>
          <div class="mw-panel"><div class="mw-liste" id="f-var"></div><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div>
      <div class="mw-feld" id="land-box-feld"><span class="mw-titel">Länder</span>
        <details class="mw" id="land-box"><summary><span id="land-text">Alle Länder</span></summary>
          <div class="mw-panel"><div class="mw-schnell"><button type="button" data-gruppe="alle">Alle</button><button type="button" data-gruppe="europa">🇪🇺 Europa</button><button type="button" data-gruppe="nordamerika">🇺🇸 USA + Kanada</button><button type="button" data-gruppe="de">🇩🇪 nur DE</button></div><div class="mw-liste" id="f-laender"></div><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div>
      <label id="motor-feld" hidden>Motor
        <select id="f-motor">
          <option value="">alle Motoren</option>
          <option value="V6">nur V6 (Benziner)</option>
          <option value="V8">nur V8</option>
          <option value="ohne-tdi">alle außer TDI (Diesel)</option>
        </select></label>
      <label id="fl-feld" hidden>Facelift
        <select id="f-fl">
          <option value="">egal</option>
          <option value="fl">nur Facelift</option>
          <option value="vfl">nur Vorfacelift</option>
        </select></label>
      <label>Auktionen
        <select id="f-auktion">
          <option value="">anzeigen</option>
          <option value="aus">ausblenden</option>
          <option value="nur">nur Auktionen</option>
        </select></label>
    </div>
  </section>

  <details class="fgruppe mehr-filter" id="mehr-filter">
    <summary class="fg-titel">➕ Weitere Filter <span class="mehr-zahl" id="mehr-zahl"></span></summary>
    <h4 class="fg-unter">💶 Preis</h4>
    <div class="fgrid">
      <label>Preis ab (€)<input class="zahl" type="number" id="f-pmin" min="0" step="1000" placeholder="egal"></label>
      <label>Preis gilt für
        <select id="f-pbasis">
          <option value="e">Kaufpreis</option>
          <option value="dp">Preis fertig in DE (inkl. Import)</option>
        </select></label>
      <label>Marktvergleich
        <select id="f-deal">
          <option value="">alle</option>
          <option value="s">🟢 nur sehr günstige</option>
          <option value="f">🟢 günstig</option>
          <option value="ff">🟢 günstig oder 🟡 fair</option>
          <option value="p">⚠️ auffällig billig (prüfen)</option>
        </select></label>
      <div class="mw-feld" id="art-box-feld"><span class="mw-titel">Angebotsart</span>
        <details class="mw" id="art-box"><summary><span id="art-text">Alle</span></summary>
          <div class="mw-panel"><div class="mw-liste" id="f-art"></div><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div>
    </div>
    <h4 class="fg-unter">🚗 Das Auto</h4>
    <div class="fgrid">
      <div class="mw-feld" id="farbe-box-feld"><span class="mw-titel">Farbe</span>
        <details class="mw" id="farbe-box"><summary><span id="farbe-text">Alle Farben</span></summary>
          <div class="mw-panel"><div class="mw-liste" id="f-farbe"></div><label class="mw-unbek">Autos, deren Farbe nicht erkannt wurde (<span id="fa-unbek-n">0</span>):
            <select id="f-fa-unbek"><option value="">trotzdem zeigen</option><option value="aus">ausblenden</option></select></label><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div>
      <div class="mw-feld" id="zustand-box-feld"><span class="mw-titel">Zustand</span>
        <details class="mw" id="zustand-box"><summary><span id="zustand-text">Alle Zustände</span></summary>
          <div class="mw-panel"><div class="mw-schnell"><button type="button" data-zgruppe="alle">Alle</button><button type="button" data-zgruppe="fahrbereit">nur ohne Schaden</button></div><div class="mw-liste" id="f-zustand"></div><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div>
      <label><span id="f-c5-titel">Richtiges Modell?</span>
        <select id="f-c5" title="✔ sicher: Fahrgestellnummer, Modelljahr oder Modellname im Inserat bestätigen es.&#10;❔ wahrscheinlich: nur aus Erstzulassung, Motor oder PS geschlossen – im Inserat nachprüfen.">
          <option value="">sicher + wahrscheinlich</option>
          <option value="sicher">nur ganz sichere</option>
        </select></label>
      <label>Umbauten / Rennwagen
        <select id="f-umbau">
          <option value="">ausblenden</option>
          <option value="alle">anzeigen</option>
          <option value="nur">nur diese</option>
        </select></label>
      <div id="ausst-gruppe" class="breit-feld"><div class="mw-feld" id="ausst-box-feld"><span class="mw-titel">Muss haben <small class="fg-hinweis">(alle angehakten)</small></span>
        <details class="mw" id="ausst-box"><summary><span id="ausst-text">egal</span></summary>
          <div class="mw-panel"><div class="mw-liste" id="f-ausst"></div><label class="mw-unbek">Autos ohne Beschreibung/Ausstattungsliste (<span id="au-unbek-n">0</span>):
            <select id="f-au-unbek"><option value="">trotzdem zeigen</option><option value="aus">ausblenden</option></select></label><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div></div>
    </div>
    <h4 class="fg-unter">🌍 Woher</h4>
    <div class="fgrid">
      <div class="mw-feld" id="quelle-box-feld"><span class="mw-titel">Quellen (Webseiten)</span>
        <details class="mw" id="quelle-box"><summary><span id="quelle-text">Alle Quellen</span></summary>
          <div class="mw-panel"><div class="mw-schnell"><button type="button" data-qgruppe="alle">Alle</button><button type="button" data-qgruppe="ohne-auktion">ohne Unfall-Auktionen</button><button type="button" data-qgruppe="nur-auktion">nur Auktionen</button></div><div class="mw-liste" id="f-quellen"></div><button type="button" class="mw-fertig">Fertig</button></div>
        </details></div>
      <label>Entfernung bis (km)<input class="zahl" type="number" id="f-dmax" min="0" step="100" placeholder="egal"></label>
    </div>
    <h4 class="fg-unter">👁 Anzeigen</h4>
    <div class="fgrid">
      <label class="breit">Welche Autos
        <select id="f-status">
          <option value="online">Nur online</option>
          <option value="offline">Nur nicht mehr online</option>
          <option value="alle">Alle</option>
          <option value="merk">⭐ Nur Merkliste</option>
          <option value="neu-ungesehen">👁 Nur noch nicht angeschaute</option>
          <option value="seit-besuch">✨ Nur neu seit meinem letzten Besuch</option>
          <option value="billiger">📉 Nur günstiger gewordene</option>
          <option value="teurer">📈 Nur teurer gewordene</option>
          <option value="vergleich">⚖ Nur meine Vergleichsliste</option>
          <option value="gesehen">👁 Nur schon angeschaute</option>
        </select></label>
      <label class="breit">🤖 Smart-Filter
        <select id="f-smart" title="Autos, die denen ähneln, die du ausgeblendet hast">
          <option value="" selected>🤖 Vermutlich unpassende markieren</option>
          <option value="aus">🤖 Vermutlich unpassende ausblenden</option>
        </select></label>
      <label class="breit">Fotos
        <select id="f-fotos" title="Autos ohne Fotos bzw. mit nicht erreichbarem Bildserver">
          <option value="mit" selected>📷 Nur Autos mit Fotos</option>
          <option value="alle">Auch Autos ohne Fotos zeigen</option>
        </select></label>
    </div>
  </details>
  <span id="mehr-aktiv" hidden></span>
  <button class="leer" id="f-reset">↺ Alle Filter zurücksetzen</button>
  <button type="button" class="filter-fertig" id="filter-fertig">✓ Autos anzeigen</button>
</div>
<div class="spalte">

<div class="suchlinks" id="merk-box" style="display:none;gap:8px;flex-wrap:wrap;align-items:center">
  <button class="merk-knopf" id="merk-speichern">💾 Merkliste für Meldungen speichern (<span id="merk-anzahl">0</span>)</button>
  <span class="klein">Gemerkte Autos (⭐ auf dem Foto) meldet der PC immer, wenn sie billiger werden oder verschwinden.
    Nach dem Merken einmal hier klicken – die Datei landet im Download-Ordner.</span>
</div>
<details class="suchlinks markt" id="markt" style="display:none"></details>
<div id="zuletzt"></div>
<div class="aktive-filter" id="aktive-filter"></div>
<div class="info" id="info"></div>
<button class="nach-oben" id="nach-oben">⬆ Filter</button>
<main id="liste"></main>
<section class="empf" id="empf" style="display:none"></section>
<details class="suchlinks weitere-seiten">
  <summary>🔎 Weitere Seiten zum selbst Nachschauen</summary>
  <p>Diese Seiten lassen keine automatische Suche zu. Tipp: Dort einmal ein kostenloses Konto anlegen
     und einen <b>E-Mail-Suchauftrag</b> für dein Auto speichern – dann meldet sich die Seite bei dir.</p>
  <div class="links">__SUCHLINKS__</div>
</details>
</div></div>

<div id="detail"><div class="d-fenster">
  <button id="d-zu" aria-label="Schließen">×</button>
  <div class="d-fotos">
    <div class="d-gross" id="d-gross"></div>
    <div class="d-daumen" id="d-daumen"></div>
  </div>
  <div class="d-info" id="d-info"></div>
</div></div>

<div id="galerie">
  <button id="g-zurueck" aria-label="Vorheriges Foto">‹</button>
  <img id="g-bild" alt="">
  <button id="g-vor" aria-label="Nächstes Foto">›</button>
  <button id="g-zu" aria-label="Schließen">×</button>
  <div id="g-text"></div>
</div>

__DATEN_LADER__
<script>
const ALLE_AUTOS = __DATEN__;
const WAECHTER = __WAECHTER__;        // Selbstprüfung des letzten Laufs je Reiter
const ANZAHL = __ANZAHL__;          // Autos online je Reiter (für die Zahlen auf den Reitern)
const KARTEN_SCHRITT = 40;         // so viele Karten auf einmal, weitere beim Runterscrollen
let RESTGRUPPEN = [], KARTEN_BEOBACHTER = null;
const PROFILE = __PROFILE__;
let PROF = "c5";
try { PROF = localStorage.getItem("c5-profil") || "c5"; } catch (e) {}
// Geteilter Link (…/#p=c6&a=<auto>) öffnet den passenden Reiter
const GETEILT = (() => { const m = /[#&]a=([^&]+)/.exec(location.hash), q = /[#&]p=(\w+)/.exec(location.hash);
  if (q) { PROF = q[1]; try { localStorage.setItem("c5-profil", PROF); } catch (e) {} }
  return m ? decodeURIComponent(m[1]) : ""; })();
if (!PROFILE[PROF]) PROF = Object.keys(PROFILE)[0];
// Teile-Finder passend zum gewählten Modell öffnen (für Modelle ohne Teile-Reiter: Hinweis statt S4-Teilen)
document.addEventListener("click", e => {
  const l = e.target.closest && e.target.closest("#teile-link");
  if (!l) return;
  const ziel = {c5: "c5", c6: "c6", c7z06: "c7z06", s4b8: "s4"}[PROF];
  l.href = "teile.html#" + (ziel || "nur:" + encodeURIComponent(String(PROFILE[PROF] || PROF).replace(/\s*\(.*/, "")));
}, true);
const HEIMAT_STD = __HEIMAT__;
const KURZ = (__PROFIL_KURZ__)[PROF] || "Corvette";
// Hintergrundbild des Reiters (frei lizenzierte Fotos von Wikimedia Commons, Fotograf wird genannt)
const HERO = __HERO__;
(() => {
  const h = HERO[PROF], kopf = document.querySelector("header");
  if (!h || !kopf) return;
  const e = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})[c]);
  kopf.classList.add("mit-bild");
  kopf.style.setProperty("--hero", `url("bilder/${h.datei}")`);
  kopf.style.setProperty("--hero-pos", h.pos || "center 60%");
  kopf.insertAdjacentHTML("beforeend", `<a class="hero-quelle" href="${e(h.seite)}" target="_blank" rel="noopener">📷 ${e(h.autor)} · ${e(h.lizenz)}</a>`);
})();
// In der Cloud sucht GitHub um :07 und :37 – nach ca. 10 Minuten ist die Seite neu (:17 / :47)
const CLOUD = __CLOUD__;
function naechsteZeigen() {
  if (!CLOUD) return;
  const jetzt = new Date();
  let z = null;
  for (let h = 0; h <= 1 && !z; h++) for (const m of [17, 47]) {
    const k = new Date(jetzt); k.setHours(jetzt.getHours() + h, m, 0, 0);
    if (k > jetzt) { z = k; break; }
  }
  const zeit = z.toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit"});
  document.getElementById("naechste").textContent = ` · nächste Aktualisierung ca. ${zeit} Uhr`;
}
naechsteZeigen();
setInterval(naechsteZeigen, 60000);
// "fertig in DE" -> "fertig in CH" für Nutzer aus der Schweiz
try {
  if (IN_CH) document.querySelectorAll('option[value="dp"], option[value="dp-auf"]').forEach(o => o.textContent = o.textContent.replace("in DE", "in CH"));
} catch (e) {}
// Der Kasten "Merkliste für Meldungen speichern" gilt nur für die PC-Version
try { if (CLOUD) document.getElementById("merk-speichern").parentElement.style.display = "none"; } catch (e) {}
let HEIM = null;
try { HEIM = JSON.parse(localStorage.getItem("c5-heimat") || "null"); } catch (e) {}
if (!HEIM) HEIM = HEIMAT_STD;
function luftlinie(h, ko) {
  const r = Math.PI / 180, p1 = h.lat * r, p2 = ko[0] * r, dp = p2 - p1, dl = (ko[1] - h.lon) * r;
  const x = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return Math.round(2 * 6371 * Math.asin(Math.sqrt(x)));
}
for (const a of ALLE_AUTOS) a.d = HEIM && a.ko ? luftlinie(HEIM, a.ko) : null;
// Wohnort in der Schweiz -> Importkosten in die Schweiz (Schätzung) und Beträge zusätzlich in CHF
try {
  const gespeichert = JSON.parse(localStorage.getItem("c5-heimat") || "null");
  if (gespeichert && gespeichert.land === undefined && gespeichert.lat != null) {
    fetch(`https://nominatim.openstreetmap.org/reverse?format=json&zoom=3&lat=${gespeichert.lat}&lon=${gespeichert.lon}`)
      .then(r => r.json()).then(j => {
        gespeichert.land = ((j.address || {}).country_code || "").toLowerCase();
        localStorage.setItem("c5-heimat", JSON.stringify(gespeichert));
        if (gespeichert.land === "ch") location.reload();
      }).catch(() => {});
  }
} catch (e) {}
const IMP_CH = __IMPORT_CH__;
const IN_CH = !!(HEIM && HEIM.land === "ch");
const ZIEL = IN_CH ? "in der Schweiz" : "in Deutschland";
const ZIEL_KURZ = IN_CH ? "CH" : "DE";
const chf = eur => Math.round(eur / IMP_CH.chf_in_eur / 10) * 10;
function importSchweiz(a) {
  if (!a.e || !a.la || a.la === "Schweiz" || a.la === "?") return null;
  const usa = ["USA", "Kanada", "Japan", "Australien", "Neuseeland"].includes(a.la);
  const gebuehr = /copart|iaai/i.test(a.q) ? IMP_CH.auktion
    : /bring a trailer/i.test(a.q) ? Math.min(a.e * 0.05, 6500) : 0;
  const transport = ["Japan", "Australien", "Neuseeland"].includes(a.la) ? IMP_CH.transport_japan : usa ? IMP_CH.transport_usa : IMP_CH.transport_europa;
  const wert = a.e + gebuehr + transport;
  const zoll = IMP_CH.zoll, autosteuer = wert * IMP_CH.autosteuer;
  const mwst = (wert + zoll + autosteuer) * IMP_CH.mwst;
  const pruefung = usa ? IMP_CH.pruefung_usa : IMP_CH.pruefung_europa;
  return {gesamt: Math.round(wert + zoll + autosteuer + mwst + pruefung), ch: true, teile: [
    ["Kaufpreis", a.e], ["Auktions-/Maklergebühr", gebuehr], ["Transport bis in die Schweiz", transport],
    ["Zoll (nach Gewicht, ca.)", zoll], [`Automobilsteuer ${Math.round(IMP_CH.autosteuer * 100)} %`, autosteuer],
    [`MWST ${String(IMP_CH.mwst * 100).replace(".", ",")} %`, mwst],
    [usa ? "Abgas-/Lärmgutachten, Umbau, MFK, Zulassung" : "MFK-Prüfung, Zulassung", pruefung]
  ].map(x => [x[0], Math.round(x[1])])};
}
if (IN_CH) for (const a of ALLE_AUTOS) { a.imp = importSchweiz(a); a.dp = a.imp ? a.imp.gesamt : a.e; }
// ---- Import-Optionen: was brauchst du wirklich? (gespeichert in diesem Browser) ----
var IMPORT_OPT_STD = {
  umbau:        {an: true,  wert: 0,   name: "Umbau, Gutachten, Abnahme", hilfe: "Umrüstung (Blinker, Licht …) und Vollabnahme/MFK. Ohne das ist keine Zulassung möglich – nur abwählen, wenn du es selbst machst oder anders löst."},
  treuhand:     {an: false, wert: 1,   pro: true, min: 50, name: "Treuhand-Service (Escrow)", hilfe: "Das Geld liegt bei einem Treuhänder, bis das Auto da ist. Ca. 1 % des Kaufpreises (mind. 50 €)."},
  check:        {an: false, wert: 250, name: "Fahrzeugcheck vor Ort (Gutachter)", hilfe: "Ein Prüfer schaut sich das Auto vor dem Kauf an (USA z. B. 200–350 $, Europa ca. 150–250 €)."},
  historie:     {an: false, wert: 40,  name: "Fahrzeughistorie (Carfax/AutoCheck)", hilfe: "Unfall-, Besitzer- und km-Historie aus der VIN (nur USA/Kanada)."},
  versicherung: {an: false, wert: 1.5, pro: true, min: 0, name: "Transportversicherung", hilfe: "Versichert das Auto auf dem Schiff, ca. 1,5 % vom Kaufpreis."},
  lieferung:    {an: false, wert: 450, name: "Lieferung vom Hafen bis vor die Tür", hilfe: "Spedition vom Ankunftshafen (Bremerhaven) zu dir."},
};
var IMPORT_OPT = JSON.parse(JSON.stringify(IMPORT_OPT_STD));
try { const g = JSON.parse(localStorage.getItem("import-optionen") || "{}"); Object.keys(g).forEach(k => { if (IMPORT_OPT[k]) Object.assign(IMPORT_OPT[k], {an: !!g[k].an, wert: +g[k].wert}); }); } catch (e) {}
function importAnpassen() {
  for (const a of ALLE_AUTOS) {
    if (!a.imp) continue;
    if (!a.imp0) a.imp0 = {gesamt: a.imp.gesamt, teile: a.imp.teile.map(x => x.slice())};
    let teile = a.imp0.teile.map(x => x.slice());
    if (!IMPORT_OPT.umbau.an) teile = teile.map(x => /umbau|gutachten|abnahme|mfk|tüv|prüfung/i.test(x[0]) ? ["Nur Zulassung (Umbau abgewählt)", 150] : x);
    const kauf = a.e || 0, usa = ["USA", "Kanada"].includes(a.la);
    Object.entries(IMPORT_OPT).forEach(([k, o]) => {
      if (k === "umbau" || !o.an || (k === "historie" && !usa)) return;
      const betrag = o.pro ? Math.max(o.min || 0, kauf * o.wert / 100) : o.wert;
      teile.push([o.name, Math.round(betrag)]);
    });
    a.imp.teile = teile;
    a.imp.gesamt = Math.round(teile.reduce((s, x) => s + (x[1] || 0), 0) + (a.imp0.gesamt - a.imp0.teile.reduce((s, x) => s + (x[1] || 0), 0)));
    a.dp = a.imp.gesamt;
  }
}
importAnpassen();
const AUTOS = ALLE_AUTOS.filter(a => a.pr === PROF);
const FILTER_SCHLUESSEL = PROF === "c5" ? "c5-filter" : "filter-" + PROF;
document.title = PROFILE[PROF] + " – alle Angebote";
$_("titel").innerHTML = PROFILE[PROF].replace(/ \((.*)\)/, (m, jahre) => ` <small>${jahre} · alle Angebote</small>`);
const MARKE_VON = id => /^c\d/.test(id) ? "Corvette" : /^s(197|550)$/.test(id) ? "Mustang" : id.startsWith("bmw") ? "BMW" : "Audi";
// Große Reiter = Marken; darunter nur die Modelle der gewählten Marke
const MARKEN = ["Corvette", "Mustang", "BMW", "Audi"].filter(m => Object.keys(PROFILE).some(id => MARKE_VON(id) === m));
const MARKE_JETZT = MARKE_VON(PROF);
try { localStorage.setItem("marke-" + MARKE_JETZT, PROF); } catch (e) {}
const MARKEN_SYMBOL = {Corvette: "🏁", Mustang: "🐎", BMW: "🔵", Audi: "⭕"};
$_("profile").innerHTML =
  `<div class="marken-tabs" role="tablist">` + MARKEN.map(m => {
    const ids = Object.keys(PROFILE).filter(id => MARKE_VON(id) === m);
    const summe = ids.reduce((s, id) => s + (ANZAHL[id] || 0), 0);
    return `<button class="marke-tab${m === MARKE_JETZT ? " an" : ""}" role="tab" data-marke="${m}"><span class="marke-symbol">${MARKEN_SYMBOL[m] || ""}</span> ${m} <small>${summe}</small></button>`;
  }).join("") + `</div>` +
  `<div class="marken-reihe modell-reihe">` + Object.keys(PROFILE).filter(id => MARKE_VON(id) === MARKE_JETZT).map(id =>
    `<button class="profil${id === PROF ? " an" : ""}" data-pr="${id}">${PROFILE[id].replace(/ \(.*/, "")} ` +
    `<small>${ANZAHL[id] || 0}</small></button>`).join("") + `</div>`;
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const liste = WAECHTER[PROF] || [], z = {};
  liste.forEach(([art]) => z[art] = (z[art] || 0) + 1);
  const teile = [];
  if (z.verschoben) teile.push(`${z.verschoben} in den richtigen Reiter verschoben`);
  if (z.entfernt) teile.push(`${z.entfernt} falsche entfernt`);
  if (z.korrigiert) teile.push(`${z.korrigiert} korrigiert`);
  if (z["prüfen"]) teile.push(`${z["prüfen"]} zum Prüfen`);
  if (z.warnung) teile.push(`⚠️ ${z.warnung} Warnung`);
  $_("waechter").hidden = false;
  $_("waechter-kopf").innerHTML = `🔎 Selbstprüfung: ${teile.length ? teile.join(" · ") : "alles plausibel ✓"}`;
  const NAME = {verschoben: "↪ verschoben", entfernt: "✕ entfernt", korrigiert: "✎ korrigiert", "prüfen": "? prüfen", warnung: "⚠️ Warnung"};
  $_("waechter-liste").innerHTML = liste.slice(0, 200).map(([art, text, titel, link]) =>
    `<div class="w-zeile w-${art === "prüfen" ? "pruefen" : art}"><b>${NAME[art] || art}</b> ` +
    (link ? `<a href="${esc(link)}" target="_blank" rel="noopener">${esc(titel || "Inserat")}</a> – ` : "") + `${esc(text)}</div>`).join("") ||
    `<div class="w-zeile">Bei diesem Reiter hat die automatische Prüfung nichts gefunden.</div>`;
  // Ergebnis des Seitentests (Test-Browser vor dem Veröffentlichen)
  if (!/seitentest=1/.test(location.search)) fetch("seitentest.json", {cache: "no-store"}).then(r => r.ok ? r.json() : null).then(s => {
    if (!s) return;
    const kopf = $_("waechter-kopf");
    if (s.ok) { kopf.innerHTML += " · Seitentest ✓"; return; }
    kopf.innerHTML += ` · ⚠️ Seitentest: ${s.probleme.length} Problem${s.probleme.length > 1 ? "e" : ""}`;
    $_("waechter-liste").insertAdjacentHTML("afterbegin", s.probleme.map(p => `<div class="w-zeile w-warnung"><b>⚠️ Seitentest</b> ${esc(p)}</div>`).join(""));
  }).catch(() => {});
})();
function ladeSchleier() {
  if (document.querySelector(".lade-schleier")) return false;
  document.body.insertAdjacentHTML("beforeend", `<div class="lade-schleier"></div>`);
  return true;
}
$_("profile").addEventListener("click", e => {
  const mk = e.target.closest("[data-marke]");
  let ziel = null;
  if (mk) {
    if (mk.dataset.marke === MARKE_JETZT) return;
    const ids = Object.keys(PROFILE).filter(id => MARKE_VON(id) === mk.dataset.marke);
    let zuletzt = null; try { zuletzt = localStorage.getItem("marke-" + mk.dataset.marke); } catch (e) {}
    ziel = ids.includes(zuletzt) ? zuletzt : ids[0];
  } else {
    const b = e.target.closest("[data-pr]"); if (!b || b.dataset.pr === PROF) return;
    ziel = b.dataset.pr;
  }
  if (!ladeSchleier()) return;   // schon am Laden – zweites Tippen ignorieren
  try { localStorage.setItem("c5-profil", ziel); } catch (e) {}
  setTimeout(() => location.reload(), 30);
});
$_("neu-laden-knopf").addEventListener("click", e => {
  if (!ladeSchleier()) return;
  e.currentTarget.classList.add("dreht");
  setTimeout(() => location.reload(), 30);
});
// Doppeltippen abfangen: derselbe Knopf innerhalb von 450 ms zählt nur einmal
(() => {
  let zuletzt = null, zeit = 0;
  document.addEventListener("click", e => {
    const el = e.target.closest("button, a, summary, [data-k], [data-ansicht], [data-empf-detail]");
    if (!el) return;
    const jetzt = performance.now();
    if (el === zuletzt && jetzt - zeit < 450) { e.stopImmediatePropagation(); e.preventDefault(); return; }
    zuletzt = el; zeit = jetzt;
  }, true);
})();
document.querySelectorAll(".links [data-pr]").forEach(el => el.hidden = !el.dataset.pr.split(" ").includes(PROF));
function $_(id) { return document.getElementById(id); }
const ZUSTAENDE = ["Totalschaden / Salvage", "Unfall / Schaden", "Defekt / Bastlerfahrzeug",
                   "Gebraucht", "Gebraucht – Clean Title"];
const Z_KLASSE = {"Totalschaden / Salvage": "z-Totalschaden", "Unfall / Schaden": "z-Unfall",
                  "Defekt / Bastlerfahrzeug": "z-Defekt", "Gebraucht": "z-Gebraucht",
                  "Gebraucht – Clean Title": "z-Clean"};
const $ = id => document.getElementById(id);
const zahl = n => n == null ? "" : Number(n).toLocaleString("de-DE", {maximumFractionDigits: 0});
const datum = s => s ? new Date(s).toLocaleDateString("de-DE") : "";
// Datum + Uhrzeit, z. B. "09.12.2026, 21:48 Uhr" – und wie lange das her ist
const zeitText = s => {
  if (!s) return "";
  const d = new Date(s);
  if (isNaN(d)) return "";
  return d.toLocaleDateString("de-DE", {day: "2-digit", month: "2-digit", year: "numeric"}) + ", " +
    d.toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit"}) + " Uhr";
};
const vorText = s => {
  const ms = Date.now() - new Date(s).getTime();
  if (!s || isNaN(ms) || ms < 0) return "";
  const min = ms / 60e3, std = min / 60, tage = std / 24;
  return min < 60 ? `vor ${Math.max(1, Math.round(min))} Min.` : std < 24 ? `vor ${Math.round(std)} Std.`
    : tage < 2 ? "gestern" : tage < 60 ? `vor ${Math.round(tage)} Tagen`
    : tage < 730 ? `vor ${Math.round(tage / 30.4)} Monaten` : `vor ${Math.round(tage / 365)} Jahren`;
};
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const FLAGGE = {"Malaysia": "🇲🇾", "Thailand": "🇹🇭", "Emirate": "🇦🇪", "Brasilien": "🇧🇷", "USA": "🇺🇸", "Kanada": "🇨🇦", "Japan": "🇯🇵", "Australien": "🇦🇺", "Neuseeland": "🇳🇿", "Deutschland": "🇩🇪", "Österreich": "🇦🇹", "Schweiz": "🇨🇭",
                "Niederlande": "🇳🇱", "Belgien": "🇧🇪", "Luxemburg": "🇱🇺", "Frankreich": "🇫🇷", "Italien": "🇮🇹",
                "Spanien": "🇪🇸", "Portugal": "🇵🇹", "Polen": "🇵🇱", "Tschechien": "🇨🇿", "Slowakei": "🇸🇰",
                "Ungarn": "🇭🇺", "Rumänien": "🇷🇴", "Bulgarien": "🇧🇬", "Schweden": "🇸🇪", "Norwegen": "🇳🇴",
                "Dänemark": "🇩🇰", "Finnland": "🇫🇮", "Großbritannien": "🇬🇧", "Liechtenstein": "🇱🇮",
                "Kroatien": "🇭🇷", "Slowenien": "🇸🇮", "Serbien": "🇷🇸", "Lettland": "🇱🇻", "Litauen": "🇱🇹",
                "Estland": "🇪🇪", "Bosnien": "🇧🇦", "Griechenland": "🇬🇷", "Irland": "🇮🇪", "Ukraine": "🇺🇦"};
const HEIMAT = HEIM ? HEIM.name : "";
$_("heimat-text").textContent = HEIM ? `📍 ab ${HEIM.name}` : "📍";
$_("heimat-knopf").textContent = HEIM ? "ändern" : "Wohnort eingeben";
// Wohnort-Popup (eigenes Fenster statt prompt(), das auf dem iPhone oft blockiert wird)
const heimPop = document.createElement("div");
heimPop.id = "heimat-popup";
heimPop.hidden = true;
heimPop.innerHTML = `<div class="hp-fenster" role="dialog" aria-modal="true" aria-labelledby="hp-titel">
  <button type="button" class="hp-zu" aria-label="Schließen">✕</button>
  <h3 id="hp-titel">📍 Dein Wohnort</h3>
  <p class="hp-info">Damit siehst du bei jedem Auto die Entfernung. Wohnst du in der Schweiz, werden die Importkosten für die Schweiz (mit CHF) gerechnet. Der Ort bleibt nur auf deinem Gerät gespeichert.</p>
  <form class="hp-form">
    <select id="hp-land" aria-label="Land">
      <option value="de">🇩🇪 Deutschland</option>
      <option value="ch">🇨🇭 Schweiz</option>
      <option value="at">🇦🇹 Österreich</option>
      <option value="li">🇱🇮 Liechtenstein</option>
      <option value="lu">🇱🇺 Luxemburg</option>
      <option value="nl">🇳🇱 Niederlande</option>
      <option value="be">🇧🇪 Belgien</option>
      <option value="fr">🇫🇷 Frankreich</option>
      <option value="it">🇮🇹 Italien</option>
      <option value="pl">🇵🇱 Polen</option>
      <option value="cz">🇨🇿 Tschechien</option>
      <option value="dk">🇩🇰 Dänemark</option>
      <option value="se">🇸🇪 Schweden</option>
      <option value="no">🇳🇴 Norwegen</option>
      <option value="gb">🇬🇧 Großbritannien</option>
      <option value="es">🇪🇸 Spanien</option>
      <option value="">🌍 anderes Land</option>
    </select>
    <input type="text" id="hp-eingabe" placeholder="PLZ und Ort, z. B. 8001 Zürich" autocomplete="postal-code" enterkeyhint="search">
    <button type="submit">Suchen</button>
  </form>
  <div class="hp-status" id="hp-status"></div>
  <div class="hp-liste" id="hp-liste"></div>
  ${HEIM ? `<button type="button" class="hp-weg">Wohnort löschen</button>` : ""}
</div>`;
document.body.appendChild(heimPop);
const hpZu = () => { heimPop.hidden = true; document.body.style.overflow = ""; };
heimPop.addEventListener("click", e => { if (e.target === heimPop || e.target.closest(".hp-zu")) hpZu(); });
document.addEventListener("keydown", e => { if (e.key === "Escape" && !heimPop.hidden) hpZu(); });
$_("heimat-knopf").onclick = () => {
  heimPop.hidden = false;
  document.body.style.overflow = "hidden";
  $_("hp-eingabe").value = HEIM ? HEIM.name : "";
  // Land vorwählen: gespeicherter Wohnort, sonst Spracheinstellung des Geräts (z. B. de-CH -> Schweiz)
  const sprLand = ((navigator.language || "").split("-")[1] || "").toLowerCase();
  const vorwahl = (HEIM && HEIM.land) || sprLand || "de";
  $_("hp-land").value = [...$_("hp-land").options].some(o => o.value === vorwahl) ? vorwahl : "de";
  $_("hp-liste").innerHTML = ""; $_("hp-status").textContent = "";
  setTimeout(() => $_("hp-eingabe").focus(), 50);
};
const weg = heimPop.querySelector(".hp-weg");
if (weg) weg.onclick = () => { localStorage.removeItem("c5-heimat"); location.reload(); };
heimPop.querySelector(".hp-form").onsubmit = async e => {
  e.preventDefault();
  const eingabe = $_("hp-eingabe").value.trim();
  if (!eingabe) return;
  $_("hp-status").textContent = "Suche …"; $_("hp-liste").innerHTML = "";
  try {
    const land = $_("hp-land").value;
    const basis = "https://nominatim.openstreetmap.org/search?format=json&limit=5&addressdetails=1&accept-language=de"
      + (land ? "&countrycodes=" + land : "");
    const nurPlz = /^\s*\d{4,5}\s*$/.test(eingabe);
    let treffer = await (await fetch(basis + (nurPlz ? "&postalcode=" + encodeURIComponent(eingabe.trim())
                                                    : "&q=" + encodeURIComponent(eingabe)))).json();
    // Nur PLZ eingegeben und nichts gefunden -> noch einmal als freie Suche im gewählten Land
    if (!treffer.length && nurPlz) treffer = await (await fetch(basis + "&q=" + encodeURIComponent(eingabe))).json();
    if (!treffer.length) { $_("hp-status").textContent = "Diesen Ort finde ich nicht. Bitte z. B. „10115 Berlin“ eingeben."; return; }
    $_("hp-status").textContent = treffer.length > 1 ? "Bitte antippen, welcher Ort gemeint ist:" : "Gefunden – bitte antippen zum Übernehmen:";
    $_("hp-liste").innerHTML = treffer.map((t, i) => `<button type="button" data-i="${i}">${esc(t.display_name)}</button>`).join("");
    $_("hp-liste").onclick = ev => {
      const b = ev.target.closest("button[data-i]"); if (!b) return;
      const t = treffer[+b.dataset.i], ad = t.address || {};
      const ort = ad.city || ad.town || ad.village || ad.municipality || ad.county || "";
      const name = /\d/.test(eingabe) || !ort ? eingabe : [ad.postcode, ort].filter(Boolean).join(" ");
      localStorage.setItem("c5-heimat", JSON.stringify({name, lat: +t.lat, lon: +t.lon,
        land: (ad.country_code || "").toLowerCase()}));
      location.reload();
    };
  } catch (err) { $_("hp-status").textContent = "Der Kartendienst ist gerade nicht erreichbar. Bitte gleich nochmal versuchen."; }
};
const MARKT = (__MARKT__)[PROF] || {jahre: [], wochen: []};
const RUECKRUFE = __RUECKRUFE__;
const SCHN = __SCHN__;
let MERK = {};
try { MERK = JSON.parse(localStorage.getItem("c5-merk") || "{}"); } catch (e) {}
function merkZahl() {
  const n = AUTOS.filter(x => MERK[x.k]).length, z = document.getElementById("merk-zahl");
  if (z) z.textContent = n ? `(${n})` : "";
}
// Angeschaute Inserate (Detailansicht geöffnet oder Originalinserat angeklickt): Schlüssel -> Datum
let GESEHEN = {};
try { GESEHEN = JSON.parse(localStorage.getItem("c5-gesehen") || "{}"); } catch (e) {}
function gesehenMerken(k) {
  if (!k || GESEHEN[k]) return;
  GESEHEN[k] = new Date().toISOString();
  try { localStorage.setItem("c5-gesehen", JSON.stringify(GESEHEN)); } catch (e) {}
  const a = AUTOS.find(x => x.k === k);
  const art = a && document.querySelector(`article[data-gr="${a.gr}"]`);
  if (art) neuZeichnen(art);
}
document.addEventListener("click", e => { const l = e.target.closest && e.target.closest("[data-gs]"); if (l) gesehenMerken(l.dataset.gs); }, true);
document.addEventListener("auxclick", e => { const l = e.target.closest && e.target.closest("[data-gs]"); if (l) gesehenMerken(l.dataset.gs); }, true);
function merkSichern() {
  try { localStorage.setItem("c5-merk", JSON.stringify(MERK)); } catch (e) {}
  $("merk-anzahl").textContent = Object.keys(MERK).length;
  merkZahl();
}
const VOR_3_TAGEN = Date.now() - 3 * 864e5;
// Letzter Besuch (je Reiter): Wer länger als 30 Minuten weg war, bekommt "neu seit deinem letzten Besuch" angezeigt
const BESUCH = (() => {
  const sch = "besuch-" + PROF;
  let d = {};
  try { d = JSON.parse(localStorage.getItem(sch) || "{}"); } catch (e) {}
  const jetzt = Date.now();
  if (!d.letzter || jetzt - d.letzter > 30 * 60e3) d.ref = d.letzter || null;
  d.letzter = jetzt;
  try { localStorage.setItem(sch, JSON.stringify(d)); } catch (e) {}
  return d.ref || null;
})();
const istNeuSeitBesuch = a => !!(BESUCH && a.on && a.gef && new Date(a.gef).getTime() > BESUCH && !AUSGEBLENDET[a.k]);
// Für immer ausgeblendete Autos (falsches Modell, keine Fotos …) – gespeichert in diesem Browser
var AUSGEBLENDET = {};
// Fotos: in der Cloud geprüft (a.fk) + im Browser nicht geladen (FOTO_KAPUTT, wird bei jedem Besuch neu getestet)
var FOTO_KAPUTT = {};
try { FOTO_KAPUTT = JSON.parse(localStorage.getItem("foto-kaputt") || "{}"); } catch (e) {}
var FOTO_HOST_KAPUTT = {}, FOTO_HOST_FEHLER = {};
try { FOTO_HOST_KAPUTT = JSON.parse(localStorage.getItem("foto-host-kaputt") || "{}"); } catch (e) {}
function fotoHost(u) { const m = /^https?:\/\/([^\/?#]+)/.exec(u || ""); return m ? m[1] : ""; }
function hatFotos(a) { return !!a.img && !a.fk && !FOTO_KAPUTT[a.k] && !FOTO_HOST_KAPUTT[fotoHost(a.img)]; }
function NUR_MIT_FOTOS() { const f = document.getElementById("f-fotos"); return !f || f.value !== "alle"; }
try { AUSGEBLENDET = JSON.parse(localStorage.getItem("ausgeblendet-" + PROF) || "{}"); } catch (e) {}
function ausgeblendetSichern() { try { localStorage.setItem("ausgeblendet-" + PROF, JSON.stringify(AUSGEBLENDET)); } catch (e) {} }
// Preisänderung: erster bekannter Preis -> jetziger Preis (Auktionsgebote zählen nicht als "teurer")
function preisAenderung(a) {
  const pv = (a.pv || []).filter(x => x.preis != null);
  if (pv.length < 2 || /auktion/i.test(a.art || "")) return null;
  const erst = pv[0].preis, jetzt = pv[pv.length - 1].preis;
  if (erst === jetzt || Math.abs(jetzt - erst) / erst < 0.005) return null;   // Kleinkram (Gebühren-Rundung) ignorieren
  let seit = pv[pv.length - 1].datum;                      // wann der Preis zuletzt geändert wurde
  for (let i = pv.length - 1; i > 0; i--) if (pv[i].preis !== pv[i - 1].preis) { seit = pv[i].datum; break; }
  const neu = !!(BESUCH && seit && new Date(seit).getTime() > BESUCH);
  return {diff: jetzt - erst, prozent: Math.round((jetzt - erst) / erst * 100), seit, neu};
}

// ---- Auswahllisten füllen ----
function optionen(el, werte, alleText) {
  el.innerHTML = (alleText ? `<option value="">${alleText}</option>` : "") +
    werte.map(w => `<option value="${esc(w)}">${esc(w)}</option>`).join("");
}
const zaehle = feld => AUTOS.reduce((m, a) => (m[a[feld]] = (m[a[feld]] || 0) + 1, m), {});
const laender = zaehle("la");
const LAENDER_LISTE = Object.keys(laender).sort((x, y) => laender[y] - laender[x] || x.localeCompare(y));
$("f-laender").innerHTML = LAENDER_LISTE.map(l =>
  `<span class="chip aus" data-l="${esc(l)}">${FLAGGE[l] || ""} ${esc(l)} <small>${laender[l]}</small></span>`).join("");
function landText() {
  const an = [...document.querySelectorAll(".chip.an[data-l]")].map(c => c.dataset.l);
  $("land-text").textContent = !an.length ? "Alle Länder"
    : an.length <= 3 ? an.map(l => `${FLAGGE[l] || ""} ${l}`).join(", ") : `${an.length} Länder gewählt`;
}
const jahre = [...new Set(AUTOS.map(a => a.j).filter(Boolean))].sort();
optionen($("f-jvon"), jahre, "egal"); optionen($("f-jbis"), jahre, "egal");
const VARIANTEN = zaehle("va");
$("f-var").innerHTML = Object.keys(VARIANTEN).filter(v => v && v !== "null" && v !== "undefined").sort((x, y) => VARIANTEN[y] - VARIANTEN[x]).map(v =>
  `<span class="chip aus" data-v="${esc(v)}">${esc(v)} <small>${VARIANTEN[v]}</small></span>`).join("");
// Mehrfachauswahl Farbe / Getriebe / Angebotsart ("-" = keine Angabe)
function mitAnzahl(id, feld, ohneText) {
  const z = {};
  AUTOS.forEach(a => { const w = a[feld] || "-"; z[w] = (z[w] || 0) + 1; });
  const werte = Object.keys(z).filter(w => w !== "-").sort((x, y) => z[y] - z[x] || x.localeCompare(y));
  $(id).innerHTML = werte.concat(z["-"] ? ["-"] : []).map(w =>
    `<span class="chip aus" data-${feld}="${esc(w)}">${w === "-" ? ohneText : esc(w)} <small>${z[w]}</small></span>`).join("");
}
mitAnzahl("f-farbe", "fa", "Farbe unbekannt");
$("fa-unbek-n").textContent = AUTOS.filter(a => !a.fa).length;
$("au-unbek-n").textContent = AUTOS.filter(a => a.ai === false).length;
mitAnzahl("f-getriebe", "ge", "unbekannt");
mitAnzahl("f-art", "ak", "keine Angabe");
// Gewählte Werte eines Dropdowns (data-Attribut)
const gewaehlt = attr => [...document.querySelectorAll(`.chip.an[data-${attr}]`)].map(c => c.dataset[attr]);
const MW = [  // [Attribut, Dropdown, Textfeld, Text bei nichts gewählt, Mehrzahl]
  ["fa", "farbe-box", "farbe-text", "Alle Farben", "Farben"], ["ge", "getriebe-box", "getriebe-text", "Alle", "gewählt"],
  ["ak", "art-box", "art-text", "Alle", "gewählt"], ["v", "var-box", "var-text", "Alle Varianten", "Varianten"],
  ["a", "ausst-box", "ausst-text", "egal", "Ausstattungen"]];
function mwText() {
  for (const [attr, box, text, alle, mehrzahl] of MW) {
    const an = [...document.querySelectorAll(`.chip.an[data-${attr}]`)].map(c => c.firstChild.textContent.trim());
    $(text).textContent = !an.length ? alle : an.length <= 2 ? an.join(", ") : `${an.length} ${mehrzahl}`;
    $(box).classList.toggle("aktiv", an.length > 0);
  }
  const zAlle = document.querySelectorAll(".chip[data-z]").length, zAn = gewaehlt("z");
  $("zustand-text").textContent = zAn.length === zAlle ? "Alle Zustände" : !zAn.length ? "keiner gewählt"
    : zAn.length <= 2 ? zAn.join(", ") : `${zAn.length} von ${zAlle} Zuständen`;
  $("zustand-box").classList.toggle("aktiv", zAn.length !== zAlle);
  $("land-box").classList.toggle("aktiv", gewaehlt("l").length > 0);
  $("quelle-box").classList.toggle("aktiv", gewaehlt("qn").length > 0);
}
const AUSST = {};
AUTOS.forEach(a => a.au.forEach(x => AUSST[x] = (AUSST[x] || 0) + 1));
const Z06_REIHE = ["Z07-Paket", "Carbon-Keramik-Bremsen", "Competition-Sitze", "Carbon-Aero-Paket", "Carbon-Dach",
  "Front-Lift", "Performance Data Recorder", "Head-up-Display", "Navigation", "Sitzbelüftung", "Napa-Leder",
  "Wildleder/Mikrofaser", "Sondermodell"];
if (PROF === "c7z06") {
  $("z06-box").hidden = false;
  $("z06-chips").appendChild($("ausst-box-feld"));   // Ausstattungs-Filter nach oben holen
  $("f-sort").value = "ausst";
}
$("f-ausst").innerHTML = Object.keys(AUSST).sort((x, y) => PROF === "c7z06"
    ? ((Z06_REIHE.indexOf(x) + 99) % 99) - ((Z06_REIHE.indexOf(y) + 99) % 99) : x.localeCompare(y)).map(x =>
  `<span class="chip aus" data-a="${esc(x)}">${esc(x)} <small>${AUSST[x]}</small></span>`).join("");
const quellen = zaehle("q");
const QUELLEN_LISTE = Object.keys(quellen).sort((x, y) => quellen[y] - quellen[x] || x.localeCompare(y));
$("f-quellen").innerHTML = QUELLEN_LISTE.map(q =>
  `<span class="chip aus" data-qn="${esc(q)}">${esc(q)} <small>${quellen[q]}</small></span>`).join("");
const IST_AUKTION = q => /copart|iaai|bring a trailer/i.test(q);
const IST_UNFALLAUKTION = q => /copart|iaai/i.test(q);
function quelleText() {
  const an = [...document.querySelectorAll(".chip.an[data-qn]")].map(c => c.dataset.qn);
  $("quelle-text").textContent = !an.length ? "Alle Quellen" : an.length <= 2 ? an.join(", ") : `${an.length} Quellen gewählt`;
}
$("f-zustand").innerHTML = ZUSTAENDE.map(z =>
  `<span class="chip an" data-z="${esc(z)}">${esc(z)}</span>`).join("");

// Aufklappliste nach links ausrichten, wenn sie rechts über den Rand ginge
document.addEventListener("toggle", e => {
  const d = e.target; if (!d.classList || !d.classList.contains("mw") || !d.open) return;
  const p = d.querySelector(".mw-panel"); if (!p) return;
  p.classList.remove("rechts");
  if (p.getBoundingClientRect().right > document.documentElement.clientWidth - 6) p.classList.add("rechts");
}, true);
// ---- Filter merken (bleiben beim nächsten Öffnen erhalten) ----
const MOTOR_PROFILE = ["s4b8", "s4b9", "s5_8t", "s5b9"];
const FELDER = ["f-suche", "f-sort", "f-fotos", "f-smart", "f-auktion", "f-dmax", "f-c5", "f-umbau", "f-jvon", "f-jbis",
                "f-pmax", "f-kmmax", "f-status", "f-pmin",
                "f-pbasis", "f-deal", "f-paket", "f-punkte", "f-motor", "f-fl", "f-fa-unbek", "f-au-unbek"];
if (MOTOR_PROFILE.includes(PROF)) { $("motor-feld").hidden = false; $("fl-feld").hidden = false; }
function laden() {
  try {
    const g = JSON.parse(localStorage.getItem(FILTER_SCHLUESSEL) || "{}");
    FELDER.forEach(f => { if (g[f] != null && [...($(f).options || [{value: g[f]}])].some(o => o.value == g[f])) $(f).value = g[f]; });
    if (g.zustand) document.querySelectorAll(".chip[data-z]").forEach(c => c.classList.toggle("an", g.zustand.includes(c.dataset.z)));
    if (g.ausst) document.querySelectorAll(".chip[data-a]").forEach(c => c.classList.toggle("an", g.ausst.includes(c.dataset.a)));
    const laenderAlt = g.laender || (g["f-land"] ? [g["f-land"]] : []);
    document.querySelectorAll(".chip[data-l]").forEach(c => c.classList.toggle("an", laenderAlt.includes(c.dataset.l)));
    const quellenAlt = g.quellen || (g["f-quelle"] ? [g["f-quelle"]] : []);
    document.querySelectorAll(".chip[data-qn]").forEach(c => c.classList.toggle("an", quellenAlt.includes(c.dataset.qn)));
    const varAlt = g.varianten || (g["f-var"] ? [g["f-var"]] : []);
    document.querySelectorAll(".chip[data-v]").forEach(c => c.classList.toggle("an", varAlt.includes(c.dataset.v)));
    for (const [attr, alt] of [["fa", "f-farbe"], ["ge", "f-getriebe"], ["ak", "f-art"]]) {
      const w = g["mw_" + attr] || (g[alt] ? [g[alt]] : []);
      document.querySelectorAll(`.chip[data-${attr}]`).forEach(c => c.classList.toggle("an", w.includes(c.dataset[attr])));
    }
  } catch (e) {}
  landText();
  quelleText();
  mwText();
}
function merken() {
  const g = {}; FELDER.forEach(f => g[f] = $(f).value);
  g.zustand = [...document.querySelectorAll(".chip.an[data-z]")].map(c => c.dataset.z);
  g.ausst = [...document.querySelectorAll(".chip.an[data-a]")].map(c => c.dataset.a);
  g.laender = [...document.querySelectorAll(".chip.an[data-l]")].map(c => c.dataset.l);
  g.quellen = [...document.querySelectorAll(".chip.an[data-qn]")].map(c => c.dataset.qn);
  g.varianten = [...document.querySelectorAll(".chip.an[data-v]")].map(c => c.dataset.v);
  for (const attr of ["fa", "ge", "ak"]) g["mw_" + attr] = gewaehlt(attr);
  try { localStorage.setItem(FILTER_SCHLUESSEL, JSON.stringify(g)); } catch (e) {}
}

// ---- Filtern, sortieren, anzeigen ----
// Audi S4/S5: Motor (V6/V8/TDI) und Facelift stehen in der Variante, z. B. "S5 Coupé · V8 · Vorfacelift"
function motorPasst(a) {
  if (!MOTOR_PROFILE.includes(PROF)) return true;
  const m = $("f-motor").value, f = $("f-fl").value, va = a.va || "";
  if (m === "V8" && !/V8/.test(va)) return false;
  if (m === "V6" && (!/V6/.test(va) || /TDI/.test(va))) return false;
  if (m === "ohne-tdi" && /TDI/.test(va)) return false;
  if (f === "fl" && !/(^|· )Facelift/.test(va)) return false;
  if (f === "vfl" && !/Vorfacelift/.test(va)) return false;
  return true;
}
function zeigen() {
  if (!smartLernen.fertig) { smartLernen.fertig = true; try { smartLernen(); } catch (e) {} }
  merken();
  mwText();
  // Hinweis, wenn unter "Weitere Filter" (eingeklappt) etwas eingestellt ist
  const mehrAktiv = ["f-pmin", "f-deal"].some(f => $(f).value) ||
    $("f-pbasis").value === "dp" || (PROF !== "c7z06" && document.querySelectorAll(".chip.an[data-a]").length > 0);
  void mehrAktiv;
  const suche = $("f-suche").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const laenderAn = new Set([...document.querySelectorAll(".chip.an[data-l]")].map(c => c.dataset.l)), jvon = +$("f-jvon").value || 0, jbis = +$("f-jbis").value || 9999;
  const pmax = +$("f-pmax").value || 0, kmmax = +$("f-kmmax").value || 0;
  const varAn = new Set([...document.querySelectorAll(".chip.an[data-v]")].map(c => c.dataset.v)), status = $("f-status").value;
  const quellenAn = new Set([...document.querySelectorAll(".chip.an[data-qn]")].map(c => c.dataset.qn)), dmax = +$("f-dmax").value || 0, nurSicher = $("f-c5").value === "sicher";
  const zust = new Set([...document.querySelectorAll(".chip.an[data-z]")].map(c => c.dataset.z));
  const ausst = [...document.querySelectorAll(".chip.an[data-a]")].map(c => c.dataset.a);
  const pmin = +$("f-pmin").value || 0;
  const pfeld = $("f-pbasis").value === "dp" ? "dp" : "e", deal = $("f-deal").value;
  const faAn = new Set(gewaehlt("fa")), geAn = new Set(gewaehlt("ge")), akAn = new Set(gewaehlt("ak"));
  const passt = (menge, wert) => !menge.size || menge.has(wert || "-");
  // Autos, über die man zu wenig weiß, fallen nicht einfach heraus (einstellbar im Auswahlfeld)
  const faUnbek = $("f-fa-unbek").value !== "aus", auUnbek = $("f-au-unbek").value !== "aus";
  const paket = $("f-paket").value, punkteMin = +$("f-punkte").value || 0;
  const paketPasst = a => {
    if (PROF !== "c7z06" || !paket) return true;
    const pk = (a.zx && a.zx.pk) || "";
    if (paket === "ohne1") return pk !== "1LZ" && (pk || a.au.includes("Head-up-Display") || a.au.includes("Navigation") || a.au.includes("Sondermodell"));
    if (paket === "2plus") return /2LZ|3LZ/.test(pk);
    return pk === "3LZ";
  };

  let liste = AUTOS.filter(a => ANSICHT === "merk" ? !!MERK[a.k] : !AUSGEBLENDET[a.k] && (!NUR_MIT_FOTOS() || hatFotos(a)) && !(SMART_MODUS() === "aus" && SMART[a.k]) &&
    (!pmin || (a[pfeld] != null && a[pfeld] >= pmin)) &&
    (!deal || (deal === "p" ? a.pa === "?" : deal === "ff" ? (a.pa === "g" || a.pa === "f") : a.ab != null && (deal === "s" ? a.ab <= -SCHN : a.pa === "g"))) &&
    (passt(faAn, a.fa) || (!a.fa && faUnbek)) && passt(geAn, a.ge) && passt(akAn, a.ak) &&
    (ausst.every(x => a.au.includes(x)) || (!a.ai && auUnbek)) &&
    paketPasst(a) && (!punkteMin || ((a.zx && a.zx.pt) || 0) >= punkteMin) &&
    (!laenderAn.size || laenderAn.has(a.la)) &&
    ($("f-auktion").value === "" || ($("f-auktion").value === "aus" ? a.ak !== "Auktion" : a.ak === "Auktion")) &&
    (!quellenAn.size || quellenAn.has(a.q)) &&
    (!dmax || (a.d != null && a.d <= dmax)) &&
    (!nurSicher || a.c5 === "sicher") &&
    ($("f-umbau").value === "alle" || ($("f-umbau").value === "nur" ? !!a.um : !a.um)) &&
    (!a.j || (a.j >= jvon && a.j <= jbis)) &&
    (!pmax || (a[pfeld] != null && a[pfeld] <= pmax)) &&
    (!kmmax || (a.km != null && a.km <= kmmax)) &&
    (!varAn.size || varAn.has(a.va)) &&
    motorPasst(a) &&
    (status === "alle" || (status === "merk" ? !!MERK[a.k]
      : status === "neu-ungesehen" ? a.on && !GESEHEN[a.k]
      : status === "seit-besuch" ? istNeuSeitBesuch(a)
      : status === "billiger" ? a.on && !!preisAenderung(a) && preisAenderung(a).diff < 0
      : status === "teurer" ? a.on && !!preisAenderung(a) && preisAenderung(a).diff > 0
      : status === "vergleich" ? VGL.includes(a.k)
      : status === "gesehen" ? !!GESEHEN[a.k]
      : (status === "online") === a.on)) &&
    zust.has(a.z) &&
    suche.every(w => [a.t, a.o, a.v, a.vin, a.f, a.g, a.va, a.la, a.b, a.bu, a.q].join(" ").toLowerCase().includes(w)));

  const ohne = (x, ersatz) => x == null ? ersatz : x;
  const sort = {
    "preis-auf": (a, b) => ohne(a.e, 1e12) - ohne(b.e, 1e12),
    "preis-ab": (a, b) => ohne(b.e, -1) - ohne(a.e, -1),
    "dp-auf": (a, b) => ohne(a.dp, 1e12) - ohne(b.dp, 1e12),
    "deal": (a, b) => ohne(a.ab, 1e6) - ohne(b.ab, 1e6),
    "jahr-ab": (a, b) => (b.j || 0) - (a.j || 0) || ohne(a.e, 1e12) - ohne(b.e, 1e12),
    "jahr-auf": (a, b) => (a.j || 9999) - (b.j || 9999) || ohne(a.e, 1e12) - ohne(b.e, 1e12),
    "km-auf": (a, b) => ohne(a.km, 1e12) - ohne(b.km, 1e12),
    "nah": (a, b) => ohne(a.d, 1e9) - ohne(b.d, 1e9) || ohne(a.e, 1e12) - ohne(b.e, 1e12),
    "neu": (a, b) => (b.gef || "").localeCompare(a.gef || ""),
    "online-neu": (a, b) => new Date(b.os || b.gef) - new Date(a.os || a.gef),
    "ende": (a, b) => endeWert(a) - endeWert(b) || ohne(a.e, 1e12) - ohne(b.e, 1e12),
    "ausst": (a, b) => ((b.zx && b.zx.pt) || 0) - ((a.zx && a.zx.pt) || 0) || ohne(a.e, 1e12) - ohne(b.e, 1e12),
  }[$("f-sort").value] || ((a, b) => ohne(a.e, 1e12) - ohne(b.e, 1e12));
  liste.sort(sort);
  let nSicher = -1;
  // Bei Farb-/Ausstattungsfilter: sicher passende Autos zuerst, die ohne Angabe danach
  if (faAn.size || ausst.length) {
    const sicher = a => (!faAn.size || (faAn.has(a.fa || "-") && !a.fq)) && ausst.every(x => a.au.includes(x));
    const s = liste.filter(sicher);
    nSicher = new Set(s.map(a => a.gr)).size;
    liste = s.concat(liste.filter(a => !sicher(a)));
  }

  // Dasselbe Auto auf mehreren Seiten -> eine Karte mit Reitern.
  // Reihenfolge der Karten = bestes Angebot der Gruppe laut Sortierung.
  const gruppen = new Map();
  liste.forEach(a => { if (!gruppen.has(a.gr)) gruppen.set(a.gr, []); gruppen.get(a.gr).push(a); });
  SICHTBAR = gruppen;

  const online = AUTOS.filter(a => a.on).length;
  $("gesamt").textContent = `${zahl(online)} online`;
  const mehrfach = [...gruppen.values()].filter(g => g.length > 1).length;
  $("info").textContent = `${zahl(gruppen.size)} Autos` + (mehrfach ? ` · ${mehrfach} auf mehreren Seiten` : "");
  if (nSicher >= 0 && nSicher < gruppen.size) $("info").textContent += ` · davon ${zahl(nSicher)} sicher passend (oben), darunter Farbe nur vom Foto geschätzt oder ohne Angabe`;
  const alle = [...gruppen.values()];
  RESTGRUPPEN = alle.slice(KARTEN_SCHRITT);
  $("liste").innerHTML = alle.length ? alle.slice(0, KARTEN_SCHRITT).map(gruppenKarte).join("") + mehrMarke() :
    (ANSICHT === "merk" ? `<div class="leer-merk">⭐ Noch nichts gemerkt.<br>Tippe auf einer Karte auf den Stern – das Auto landet hier.</div>`
     : `<div class="leer-hinweis">Keine Autos passen zu diesen Filtern.</div>`);
  const fertig = document.getElementById("filter-fertig");
  if (fertig) fertig.textContent = `✓ ${zahl(alle.length)} Autos anzeigen`;
  karteBeobachten();
  besuchHinweis();
  GEFILTERT = liste;
  aktiveFilter();
  if (typeof paketKnoepfe === "function") paketKnoepfe();
  if (ANSICHT && ANSICHT !== "liste") empfZeichnen();
}

// ---- Karten in Portionen: die nächsten kommen, sobald man in die Nähe des Listenendes scrollt ----
function mehrMarke() {
  return RESTGRUPPEN.length ? `<button type="button" class="mehr-karten" id="mehr-karten">⬇ Weitere ${zahl(RESTGRUPPEN.length)} Autos anzeigen</button>` : "";
}
function weitereKarten() {
  const marke = document.getElementById("mehr-karten");
  if (!marke || !RESTGRUPPEN.length) return;
  const teil = RESTGRUPPEN.splice(0, KARTEN_SCHRITT);
  marke.insertAdjacentHTML("beforebegin", teil.map(gruppenKarte).join(""));
  if (RESTGRUPPEN.length) marke.textContent = `⬇ Weitere ${zahl(RESTGRUPPEN.length)} Autos anzeigen`;
  else marke.remove();
}
function karteBeobachten() {
  const marke = document.getElementById("mehr-karten");
  if (!marke) return;
  marke.onclick = weitereKarten;
  if (typeof IntersectionObserver === "undefined") return;
  if (!KARTEN_BEOBACHTER) KARTEN_BEOBACHTER = new IntersectionObserver(eintraege => {
    if (eintraege.some(x => x.isIntersecting)) weitereKarten();
  }, {rootMargin: "1200px 0px"});
  KARTEN_BEOBACHTER.disconnect();
  KARTEN_BEOBACHTER.observe(marke);
}

let SICHTBAR = new Map();
const AKTIV = {};   // welcher Reiter pro Gruppe gerade gewählt ist

function gruppenKarte(g) {
  const aktiv = g.find(a => a.k === AKTIV[g[0].gr]) || g[0];
  return `<article class="auto${aktiv.on ? "" : " weg"}" data-gr="${g[0].gr}">${reiter(g, aktiv)}${karte(aktiv, g.length > 1)}</article>`;
}

function reiter(g, aktiv) {
  if (g.length < 2) return "";
  const mitPreis = g.filter(a => a.e != null);
  const billig = mitPreis.length ? mitPreis.reduce((m, a) => a.e < m.e ? a : m) : null;
  const mitWeg = g.filter(a => a.d != null);
  const nah = mitWeg.length ? mitWeg.reduce((m, a) => a.d < m.d ? a : m) : null;
  const sicher = g.some(a => a.gs);
  const kopf = `<div class="gruppen-kopf">${sicher ? "🔗 Dasselbe Auto (gleiche VIN)" : "🔗 Vermutlich dasselbe Auto"} · ` +
    `${g.length} Angebote${billig ? ` ab ${zahl(billig.e)} €` : ""}</div>`;
  return kopf + `<div class="reiter-leiste">` + g.map(a => {
    const tags = [a === billig && mitPreis.length > 1 ? "💶 günstigstes" : "", a === nah && mitWeg.length > 1 ? "📍 am nächsten" : ""]
      .filter(Boolean).join(" · ");
    return `<button class="reiter${a === aktiv ? " an" : ""}" data-k="${esc(a.k)}">` +
      `${FLAGGE[a.la] || "🌐"} ${a.e != null ? zahl(a.e) + " €" : "Preis ?"}` +
      `<small>${esc(a.q)}${a.d != null ? " · " + zahl(a.d) + " km" : ""}${tags ? "<br>" + tags : ""}</small></button>`;
  }).join("") + `</div>`;
}

// Inseratstext: übersetzt ins Deutsche (Original per Klick), sonst wie im Inserat
function textBlock(a) {
  if (!a.b && !a.bu) return "";
  if (!a.bu) return `<p class="k-text">${esc(a.b)}</p>`;
  return `<p class="k-text"><span class="ue-hin">🌐 Automatisch übersetzt · Original: ${esc(a.bsp || "Fremdsprache")}</span>${esc(a.bu)}</p>` +
    `<details class="orig"><summary>Originaltext zeigen</summary><p class="k-text">${esc(a.b)}</p></details>`;
}

function karte(a, inGruppe) {
  const marken = [];
  if (!a.on) marken.push(`<span class="marke m-weg">nicht mehr online seit ${datum(a.off)}</span>`);
  else if (istNeuSeitBesuch(a)) marken.push(`<span class="marke m-frisch" title="Seit deinem letzten Besuch dazugekommen">✨ NEU für dich</span>`);
  else if (a.gef && new Date(a.gef) > VOR_3_TAGEN) marken.push(`<span class="marke m-neu">NEU</span>`);
  const pv = a.pv.filter(x => x.preis != null);
  if (pv.length > 1) {
    const erst = pv[0].preis, jetzt = pv[pv.length - 1].preis;
    const pa = preisAenderung(a);
    if (pa && pa.diff < 0) marken.push(`<span class="marke m-billiger">📉 −${zahl(-pa.diff)} ${a.w}</span>`);
    if (jetzt > erst && (pa || /auktion/i.test(a.art))) marken.push(/auktion/i.test(a.art)
      ? `<span class="marke m-gebot">Gebot gestiegen +${zahl(jetzt - erst)} ${a.w}</span>`
      : `<span class="marke m-teurer">📈 +${zahl(jetzt - erst)} ${a.w}</span>`);
  }
  if (GESEHEN[a.k]) marken.push(`<span class="marke m-gesehen" title="Von dir angeschaut am ${datum(GESEHEN[a.k])}">👁 angeschaut ${datum(GESEHEN[a.k])}</span>`);
  if (a.um) marken.push(`<span class="marke m-vermutlich" title="Im Inserat: „${esc(a.um)}“ – sieht anders aus als eine Serien-Corvette">Umbau/Nachbau</span>`);
  if (a.c5 !== "sicher") marken.push(`<span class="marke m-vermutlich" title="Nicht 100 % sicher, ob es ${/^(s197|bmw|s4|s5|s6|s7)/.test(PROF) ? "ein" : "eine"} ${KURZ} ist: ${esc(a.c5g)} – bitte im Inserat nachprüfen">❔ wahrscheinlich ${KURZ}</span>`);
  if (a.vc && a.vc.warnung) marken.push(`<span class="marke m-teurer" title="${esc(a.vc.warnung)}">⚠ VIN prüfen</span>`);
  // Import-Rechner
  const inChf = eur => IN_CH ? ` <small>(≈ ${zahl(chf(eur))} CHF)</small>` : "";
  const imp = a.imp ? `<details class="import"><summary>🚢 ≈ <b>${zahl(a.imp.gesamt)} €</b>${inChf(a.imp.gesamt)} fertig ${ZIEL} (inkl. Import)</summary>
      <table>${a.imp.teile.filter(t => t[1]).map(t => `<tr><td>${esc(t[0])}</td><td>${zahl(t[1])} €${IN_CH ? ` <small>≈ ${zahl(chf(t[1]))} CHF</small>` : ""}</td></tr>`).join("")}
      <tr><td><b>Gesamt (Schätzung)</b></td><td><b>${zahl(a.imp.gesamt)} €</b>${inChf(a.imp.gesamt)}</td></tr></table>
      ${a.imp.oldtimer ? "Über 30 Jahre: als Sammlerfahrzeug 0 % Zoll, 7 % Steuer (nur im Originalzustand)." : ""}
      ${a.imp.ch ? "Schätzung für die Schweiz. Beim Kauf in der EU kann man sich die dortige Mehrwertsteuer bei der Ausfuhr oft zurückholen." : ""}
      ${/Totalschaden|Unfall|Defekt/.test(a.z) ? "<br>⚠ Reparaturkosten sind nicht eingerechnet!" : ""}
      <button type="button" class="k3 imp-knopf" data-impopt="1">⚙️ Anpassen: Umbau, Treuhand, Fahrzeugcheck …</button>
      </details>` : "";
  // Preis-Ampel (Vergleich mit ähnlichen Autos derselben Variante und Region; Ausreißer und Doppel-Inserate zählen nicht)
  const AMPEL = {g: ["🟢", "günstig", "gut"], f: ["🟡", "fair", "fair"], t: ["🔴", "teuer", "teuer"],
                 "?": ["⚠️", "prüfen", "pruefen"], i: ["🚢", "Import", "pruefen"]};
  const amp = AMPEL[a.pa];
  const mwTxt = a.mw ? `Marktwert ähnlicher Autos ≈ ${zahl(a.mw)} € (${a.vn} Vergleichsautos, Preise fertig in DE)` : "";
  const dealText = !amp ? "" : `<div class="deal${a.pa === "t" ? " teuer" : a.pa === "?" || a.pa === "i" ? " pruefen" : ""}">` + (
    a.pa === "?" ? `⚠️ Auffällig billig${a.mw ? ` – ähnliche Autos kosten ≈ ${zahl(a.mw)} €` : ""}. Oft eine Anzahlung, ein Import-Angebot ohne Transport/Zoll, ein Schaden oder ein Lockangebot – Inserat genau lesen.`
    : a.pa === "i" ? "🚢 Import-/Auktionsangebot: der Preis ist meist ohne Transport, Zoll oder Reparatur."
    : `${amp[0]} Preis ${amp[1]} – ${mwTxt}`) + `</div>`;
  const marktBadge = !amp ? "" : `<span class="k-markt ${a.ab != null && a.ab <= -SCHN ? "top" : amp[2]}" title="${esc(mwTxt || amp[1])}">` +
    `${amp[0]}<small>${a.ab != null && a.ab <= -SCHN ? "sehr günstig" : amp[1]}</small></span>`;
  // VIN-Check und Rückrufe
  const rjahr = (a.vc && a.vc.jahr) || a.j;
  const rr = /^(bmw|s4|s5|s6|s7)/.test(PROF) ? [] : RUECKRUFE[PROF === "s197" ? "mustang:" + rjahr : rjahr] || [];
  const vinText = a.vc ? `<br><b>VIN-Check (US-Behörde):</b> <span class="${a.vc.ok ? "vin-ok" : "vin-warn"}">${a.vc.ok ? "✔" : "⚠"} ${esc(a.vc.text)}${a.vc.warnung ? " – " + esc(a.vc.warnung) : ""}</span>` : "";
  const rueckText = rr.length ? `<details class="rueck"><summary>🔧 ${rr.length} Rückruf${rr.length > 1 ? "e" : ""} für Modelljahr ${rjahr} – beim Kauf nachfragen, ob erledigt</summary><ul>` +
    rr.map(r => `<li><b>${esc(r.teil)}</b> (${esc(r.nr)}): ${esc(r.text)}</li>`).join("") + `</ul></details>` : "";
  // Merkliste
  const m = MERK[a.k];
  const merkText = m ? `<div class="gemerkt">⭐ Gemerkt am ${datum(m.t)}${m.p != null && a.e != null && m.p !== a.e ?
      ` · damals ${zahl(m.p)} €, jetzt <b>${a.e < m.p ? "−" : "+"}${zahl(Math.abs(a.e - m.p))} €</b>` : ""}
      <textarea class="notiz" data-k="${esc(a.k)}" placeholder="Deine Notiz, z. B. Verkäufer angerufen …">${esc(m.n || "")}</textarea></div>` : "";
  const preis = a.p ? `${zahl(a.p)} ${esc(a.w)}${a.w !== "EUR" && a.e ? `<small>≈ ${zahl(a.e)} €</small>` : ""}${IN_CH && a.e && a.w !== "CHF" ? `<small>≈ ${zahl(chf(a.e))} CHF</small>` : ""}`
                    : (/auktion/i.test(a.art) ? `noch kein Gebot / Preis offen` : `Preis auf Anfrage`)
                    + (a.ph ? `<small title="Der Verkäufer hat einen Platzhalter-Preis eingetragen – zählt nicht als Schnäppchen">eingetragen: ${zahl(a.ph)} ${esc(a.w)} (Platzhalter)</small>` : "");
  const artText = (a.art && a.art !== "Festpreis" ? `<div class="art">${esc(a.art)}</div>` : "") + auktionsZeile(a);
  const zKlasse = Z_KLASSE[a.z] || "z-Gebraucht";
  const ezText = a.ez && String(a.ez).slice(0, 4) !== String(a.j) ? `EZ ${esc(a.ez)}` : "";
  const fakten = [a.j && `<b>${a.j}</b>`, ezText, a.km != null && `${zahl(a.km)} km${a.kq ? ' <small title="aus dem Inseratstext/der Inseratsseite gelesen">(lt. Inserat)</small>' : ''}`,
                  a.ps && `${a.ps} PS`, a.va && esc(a.va), esc(a.ge || a.g || ""),
                  esc(a.f || (a.fa ? a.fa + (a.fq ? " (lt. Foto)" : "") : ""))].filter(Boolean);
  const paketText = a.zx ? `<div class="paket">${a.zx.pk ? `<b class="pk pk-${a.zx.pk.slice(0, 1)}">${esc(a.zx.pk)}</b>` +
      `<small> ${a.zx.pq === "VIN" ? "laut VIN ✔" : esc(a.zx.pq || "")}</small>` : `<b class="pk">Paket ?</b><small> nicht angegeben</small>`}` +
      ` · <span title="3LZ 3 · 2LZ 1 · Z07 3 · Keramik 2 · Comp-Sitze 2 · Carbon-Aero/-Dach, Lift, PDR, Sondermodell je 1">` +
      `Ausstattung ${"★".repeat(Math.min(5, Math.round((a.zx.pt || 0) / 3)))}${"☆".repeat(5 - Math.min(5, Math.round((a.zx.pt || 0) / 3)))} (${a.zx.pt || 0} P.)</span></div>` : "";
  const auSort = a.au.slice().sort((x, y) => ((typeof BEGEHRT !== "undefined" && BEGEHRT[y]) || 0) - ((typeof BEGEHRT !== "undefined" && BEGEHRT[x]) || 0));
  const ausstText = paketText + (a.au.length ? `<div class="ausst">${auSort.slice(0, 6).map(x => `<span>${esc(x)}</span>`).join("")}${auSort.length > 6 ? `<span class="mehr" title="${esc(auSort.slice(6).join(", "))}">+${auSort.length - 6}</span>` : ""}</div>` : "");
  const ersatzBild = esc((a.fo[0] || "").replace(/'/g, "%27"));
  const mkText = merkmalBlock(a);
  const mkKurz = merkmalKurz(a);
  const verlauf = pv.length > 1 ? `<br>Preisverlauf: ${pv.map(x => `${datum(x.datum)}: ${zahl(x.preis)}`).join(" → ")}` : "";
  const weg = a.d != null ? ` · <span class="weg-dist" title="Luftlinie nach ${esc(HEIMAT)}">≈ ${zahl(a.d)} km</span>` : "";
  return `
    <div class="bild" data-k="${esc(a.k)}">
      ${a.img ? `<img loading="lazy" src="${esc(a.img)}" alt="${esc(a.t)}" referrerpolicy="no-referrer"
                 data-ersatz="${ersatzBild}" onerror="fotoFehler(this)">` : a.fx ? FOTO_SERVER_WEG : KEIN_FOTO}
      <div class="marken">${marken.join("")}</div>
      <button type="button" class="weg-knopf" data-weg="${esc(a.k)}" title="Für immer ausblenden (falsches Modell, keine Fotos …)" aria-label="Ausblenden">✕</button>
      <button class="stern${m ? " an" : ""}" data-merk="${esc(a.k)}" title="${m ? "Von der Merkliste nehmen" : "Merken"}">${m ? "★" : "☆"}</button>
      ${(a.fz || a.fo.length) > 1 ? `<span class="anzahl">📷 ${a.fz || a.fo.length}</span>` : ""}
    </div>
    <div class="inhalt">
      <div class="k-kopf"><div class="preis">${preis}</div>${marktBadge}</div>
      ${a.imp ? `<div class="k-fertig">🚢 fertig ${ZIEL} ≈ <b>${zahl(a.imp.gesamt)} €</b>${inChf(a.imp.gesamt)} <span class="klein">inkl. Import</span></div>` : ""}
      ${artText}
      <div class="titel">${esc(a.t)}</div>
      <div class="k-fakten">
        <span><small>Baujahr</small><b>${a.j || "–"}${a.jq ? '<small title="Nicht von der Seite geliefert – aus Erstzulassung/Inseratstext">*</small>' : ""}</b></span>
        <span><small>Kilometer</small><b>${a.km != null ? zahl(a.km) : "–"}</b></span>
        <span><small>Getriebe</small><b>${/schalt/i.test(a.ge || a.g || "") ? "Schalter" : /autom/i.test(a.ge || a.g || "") ? "Automatik" : "–"}</b></span>
        <span><small>Variante</small><b>${esc((a.va || "–").replace("Coupé (Targa)", "Targa"))}</b></span>
      </div>
      <div class="ort">${FLAGGE[a.la] || "📍"} ${esc(a.la)}${a.o ? " · " + esc(a.o) : ""}${weg}</div>
      <div class="hinweise">${smartHinweis(a)}<span class="zustand ${zKlasse}" title="${esc(a.zd)}">${esc(a.z)}</span>${preisHinweis(a)}${wiederHinweis(a)}${echtHinweis(a)}${reparaturHinweis(a)}${mkKurz}${seltenText(a)}${(() => { const h = herkunft(a); return h.kurz ? `<span class="klima" title="${esc(h.g.map(x => x[1]).join(" · "))}">${h.kurz}</span>` : ""; })()}</div>
      ${ausstText}
      <details class="k-details"><summary>Mehr Infos <span class="klein">Zustand · Import · Mängel · Checkliste</span></summary>
        ${dealText}
        ${imp}
        <p><b>Zustand:</b> ${esc(a.zd)}<br><b>Wirklich ${/^(s197|bmw|s4|s5|s6|s7)/.test(PROF) ? "ein" : "eine"} ${KURZ}?</b> ${a.c5 === "sicher" ? "✔ Ja, sicher" : "❔ Wahrscheinlich – bitte im Inserat nachprüfen"} (${esc(a.c5g)})<br>` +
        `${fakten.length ? `<b>Daten:</b> ${fakten.join(" · ")}<br>` : ""}${a.v ? `<b>Verkäufer:</b> ${esc(a.v)}<br>` : ""}<b>VIN:</b> ${esc(a.vin || "–")}${vinText}<br><b>Quelle:</b> ${esc(a.q)}${verlauf}</p>
        ${mkText}
        ${reparaturBox(a)}
        ${checkliste(a)}
        ${echtDetails(a)}
        ${preisKurve(a)}
        ${textBlock(a)}
      </details>
      ${merkText}
      <div class="zeiten" title="zuletzt gesehen ${zeitText(a.zg)}">
        ${a.os ? `<span title="Datum laut ${esc(a.q)}">📅 online seit <b>${datum(a.os)}</b></span>` : ""}
        <span title="Wann die Suche dieses Inserat zum ersten Mal gefunden hat – ${zeitText(a.gef)}">🕒 bei dir seit <b>${datum(a.gef)}</b> <small>(${vorText(a.gef)})</small></span>
      </div>
      <div class="knoepfe">
        <a class="k1" data-gs="${esc(a.k)}" href="${esc(a.l)}" target="_blank" rel="noopener">Inserat öffnen</a>
        ${a.hl ? `<a class="k2" href="${esc(a.hl)}" target="_blank" rel="noopener noreferrer">Beim Händler</a>` : ""}
      </div>
      <div class="knoepfe2">
        <button type="button" class="k3${VGL.includes(a.k) ? " an" : ""}" data-vgl="${esc(a.k)}">${VGL.includes(a.k) ? "✓ Im Vergleich" : "⚖ Vergleichen"}</button>
        <button type="button" class="k3" data-teilen="${esc(a.k)}">📤 Teilen</button>
        <button type="button" class="k3 k3-weg" data-weg="${esc(a.k)}" title="Für immer ausblenden">🚫</button>
      </div>
    </div>`;
}

// ---- Auktionen: Restzeit (zählt live herunter) ----
function endeWert(a) {
  const t = a.ae ? Date.parse(a.ae) : NaN;
  return isNaN(t) ? 9e15 : (t < Date.now() ? 8e15 + t : t);  // laufende zuerst, beendete danach
}
function restzeit(ae, istBat) {
  const ms = Date.parse(ae) - Date.now();
  const wann = new Date(ae).toLocaleString("de-DE", {weekday: "short", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit"});
  if (ms <= 0) return {text: istBat ? "Auktion beendet – Ergebnis im Inserat" : "Auktion hat begonnen/ist vorbei – Ergebnis im Inserat", klasse: "vorbei"};
  const min = Math.floor(ms / 60000), std = Math.floor(min / 60), tage = Math.floor(std / 24);
  const dauer = tage >= 2 ? `${tage} Tagen` : std >= 1 ? `${std} Std ${min % 60} Min` : `${min} Min`;
  const was = istBat ? "endet in" : "Live-Auktion in";
  return {text: `⏱ ${was} ${dauer} <small>(${wann} Uhr)</small>`, klasse: std < 1 ? "gleich" : std < 24 ? "bald" : ""};
}
function auktionsZeile(a) {
  if (!/auktion/i.test(a.art)) return "";
  const istBat = /Bring a Trailer/.test(a.q);
  const stand = a.zg ? `Gebot Stand ${new Date(a.zg).toLocaleString("de-DE", {day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit"})} Uhr · ` +
    (istBat ? "wird alle 30 Min aktualisiert" : "wird täglich aktualisiert") : "";
  const nurLive = /IAAI/.test(a.q) && !a.p;
  const standText = nurLive ? "Bei IAAI wird erst in der Live-Auktion geboten – vorher gibt es kein Gebot" : stand;
  if (!a.ae) return standText ? `<div class="gebot-stand">${standText}</div>` : "";
  const r = restzeit(a.ae, istBat);
  return `<div class="restzeit ${r.klasse}" data-ende="${esc(a.ae)}" data-bat="${istBat ? 1 : ""}">${r.text}</div>` +
    (standText && a.on ? `<div class="gebot-stand">${standText}</div>` : "");
}
// jede halbe Minute die angezeigten Restzeiten nachstellen
setInterval(() => {
  if (typeof document.querySelectorAll !== "function") return;
  document.querySelectorAll(".restzeit[data-ende]").forEach(el => {
    const r = restzeit(el.dataset.ende, !!el.dataset.bat);
    el.innerHTML = r.text; el.className = "restzeit " + r.klasse;
  });
}, 30000);

// ---- Aus dem Inseratstext erkannt (Ausstattung, Mängel, Reparaturen …) ----
const MK_ARTEN = [
  ["ma", "⚠️ Mängel / Probleme laut Inserat", "mk-ma"],
  ["re", "🔧 Repariert / erneuert", "mk-re"],
  ["um", "⚙️ Umbauten / nicht original", "mk-um"],
  ["pl", "👍 Pluspunkte", "mk-pl"],
];
const C7_CHECK = [
  ["Felgen", /Felge|Räder/, "Felgen innen auf Risse prüfen lassen (bekanntes Z06-Thema)"],
  ["Überhitzung", /Kühl/, "Bei MJ 2015/16: Kühlungs-Update/Kompressor-Deckel gemacht? Rennstrecken-Einsatz?"],
  ["Automatik", /Getriebe/, "8-Gang-Automatik: Ruckeln/Schütteln beim Beschleunigen? Getriebeöl-Spülung (Rundschreiben) gemacht?"],
  ["Schalter", /Kupplung/, "7-Gang: Kupplung trennt sauber, keine Schleifgeräusche?"],
  ["Unterboden", /Lack|Kratzer|Unfall/, "Frontsplitter/Unterboden: Aufsetzspuren, Risse?"],
  ["Bremsen", /Bremse/, "Carbon-Keramik-Bremsen: Zustand der Scheiben (sehr teuer im Ersatz)"],
  ["Reifen", /Reifen/, "Reifenalter (Cup 2 / Run-Flat) – DOT-Nummer prüfen"],
  ["Historie", /Unfall|Carfax/, "Carfax/Autocheck, Rennstrecken-Nutzung, Track-Mods?"],
];
const C6_CHECK = [
  ["Z06/427 (LS7)", /Motor|Ventil|Öl/, "Nur Z06/427 (LS7): Ventilführungen geprüft/gemacht? (bekanntes Problem – Nachweis/Rechnung?)"],
  ["Lenkradschloss", /Lenkradschloss/, "„Service Steering Column“-Meldung? Rückruf/Abschaltung erledigt?"],
  ["Türöffner", /Elektrik|Batterie|Tür/, "Elektrische Türöffner (innen/außen) gehen zuverlässig? Notentriegelung bekannt?"],
  ["Öl", /Undicht|Öl/, "Ölverlust (Ölwanne, Hauptdichtring hinten)? Ölverbrauch?"],
  ["Kupplung (Schalter)", /Kupplung/, "Kupplung trennt sauber? Nehmerzylinder/Leitung entlüftet (bekannt bei C6)?"],
  ["Automatik", /Getriebe/, "Ab 2006 Paddle-Shift-Automatik: schaltet weich, kein Rucken?"],
  ["Dach", /Verdeck|Targa|Glasdach/, "Targa-Dach/Verdeck dicht, Dichtungen ok? Elektrisches Verdeck (Cabrio) funktioniert?"],
  ["Fahrwerk", /Fahrwerk|Stoßdämpfer/, "Magnetic Ride (falls vorhanden): Warnmeldung? Dämpfer sehr teuer."],
];
const AUDI_CHECK = [
  ["Steuerkette / Kette", /Kette|Motor/, "Rasseln beim Kaltstart? (S5 4.2 V8: Steuerkette hinten – teuer)"],
  ["Ölverbrauch", /Öl/, "Ölverbrauch fragen (4.0 TFSI / 4.2 V8 / 3.0 TFSI)?"],
  ["Getriebe", /Getriebe|Kupplung/, "S tronic (DSG): Ruckeln beim Anfahren? Mechatronik/Ölwechsel nachweisbar?"],
  ["Wasserpumpe/Thermostat", /Kühl|Wasser/, "3.0 TFSI: Wasserpumpe/Thermostat schon getauscht?"],
  ["Fahrwerk", /Fahrwerk|Luft/, "Luftfahrwerk (S6) steht nachts? Adaptive Dämpfer Warnung?"],
];
const BMW_CHECK = [
  ["Kühlung", /Kühl|Wasserpumpe|Thermostat/, "Elektrische Wasserpumpe/Thermostat schon getauscht? (typisch ab ca. 100.000 km)"],
  ["Öl", /Undicht|Öl/, "Ölfiltergehäuse- und Ventildeckeldichtung dicht? (Ölgeruch, Flecken unten)"],
  ["Turbo", /Turbo|Lader/, "Rasseln beim Gaswegnehmen (Wastegate, beim N55 bekannt)?"],
  ["Verteilergetriebe", /Getriebe|Antrieb/, "xDrive: Ruckeln/Knacken beim Rangieren mit Lenkeinschlag (Verteilergetriebe)?"],
  ["Fahrwerk", /Fahrwerk|Querlenker|Stoßdämpfer/, "Querlenker/Zugstreben vorne ausgeschlagen (Poltern, unruhiges Bremsen)?"],
];
const C5_CHECK = [
  ["Lenkradschloss", /Lenkradschloss/, "„Service Steering Column“-Meldung? Rückruf erledigt?"],
  ["Klappscheinwerfer", /Scheinwerfermotor/, "gehen beide Scheinwerfer sauber auf und zu?"],
  ["Fahrersitz", /Sitze|Verschleiß/, "Sitzwange links abgewetzt? (sehr typisch)"],
  ["Öl", /Undicht|Öl/, "Ölverlust am Motor hinten (Hauptdichtring) / Ölverbrauch?"],
  ["ABS/Traktion", /Kontrollleuchte|Steuergerät/, "ABS-/Traktions-Warnleuchte (EBCM)?"],
  ["Tankanzeige", /Benzinpumpe|Kraftstoff/, "Tankanzeige spinnt? (Tankgeber, bekannt bei C5)"],
  ["Dach", /Verdeck|Targa|Glasdach/, "Dichtungen von Targa-Dach/Verdeck dicht?"],
  ["Kupplung (Schalter)", /Kupplung/, "Kupplung trennt sauber? (Nehmer-/Geberzylinder)"],
];
function merkmalKurz(a) {
  const mk = a.mk || {};
  const t = [mk.ma && `⚠️ ${mk.ma.length} Mängel`, mk.re && `🔧 ${mk.re.length} erneuert`,
             mk.um && `⚙️ ${mk.um.length} Umbauten`, mk.pl && `👍 ${mk.pl.length} Plus`].filter(Boolean);
  return t.length ? `<div class="mk-kurz" title="Aus dem Inseratstext erkannt – Klick aufs Foto zeigt alles">${t.join(" · ")}</div>` : "";
}
function merkmalBlock(a) {
  const mk = a.mk || {};
  let h = "";
  if (mk.au && mk.au.length) h += `<div class="mk-titel">✅ Ausstattung</div><div class="mk-chips">${mk.au.map(x => `<span>${esc(x)}</span>`).join("")}</div>`;
  for (const [k, titel, klasse] of MK_ARTEN) {
    if (!mk[k]) continue;
    h += `<div class="mk-titel">${titel}</div><ul class="mk-liste ${klasse}">` +
      mk[k].map(([n, b]) => `<li><b>${esc(n)}</b>${b ? `<q>${esc(b)}</q>` : ""}</li>`).join("") + `</ul>`;
  }
  if (a.al && a.al.length) h += `<details class="mk-seite"><summary>Ausstattungsliste der Seite (${a.al.length})${a.alu ? " · 🌐 übersetzt" : ""}</summary>${(a.alu || a.al).map(esc).join(" · ")}${a.alu ? `<details class="orig"><summary>Original</summary>${a.al.map(esc).join(" · ")}</details>` : ""}</details>`;
  const alles = JSON.stringify(mk);
  const check = (PROF.startsWith("bmw") ? BMW_CHECK : /^s[4567]/.test(PROF) ? AUDI_CHECK : PROF === "c7z06" ? C7_CHECK : PROF === "c6" ? C6_CHECK : C5_CHECK).map(([n, re, frage]) => `<li class="${re.test(alles) ? "erwaehnt" : ""}"><b>${n}:</b> ${frage}</li>`).join("");
  let hinweis;
  if (!a.tx) hinweis = "Der Inseratstext wird gerade nach und nach eingelesen (bei jedem Suchlauf ein Stück, nachts viel). Schau später nochmal – oder öffne das Inserat.";
  else if (!h) hinweis = /IAAI|Copart/.test(a.q) ? "Versicherungsauktion: Es gibt keinen Verkäufertext – die Schadensangaben der Auktion stehen oben beim Zustand." : "Im Inserat steht nichts Auswertbares zu Ausstattung, Mängeln oder Reparaturen.";
  else hinweis = "Automatisch aus dem Inseratstext erkannt – die Originalsätze stehen dabei. Keine Garantie: Im Zweifel den Text unten bzw. das Inserat lesen und beim Verkäufer nachfragen.";
  return `<div class="merkmale"><div class="mk-kopf">📋 Aus dem Inserat erkannt</div>${h}<p class="mk-hinweis">${hinweis}</p>
    <details class="mk-check"><summary>🔍 Bei Besichtigung prüfen (typische Schwachstellen)</summary><ul>${check}</ul>
    <small>Fett markiert = im Inserat schon erwähnt.</small></details></div>`;
}

// ---- Foto lädt nicht: erst das Online-Foto versuchen, sonst ein sauberer Hinweis ----
const KEIN_FOTO = `<div class="kein-foto">📷<br>Kein Foto<br><small>im Inserat ansehen</small></div>`;
const FOTO_SERVER_WEG = `<div class="kein-foto">📷<br><small>Foto-Server des Händlers gerade nicht erreichbar.<br>Wird nachts erneut versucht –<br>oder im Inserat ansehen.</small></div>`;
function fotoFehler(img) {
  const ersatz = img.dataset.ersatz;
  if (ersatz && img.getAttribute("src") !== ersatz) { img.setAttribute("src", ersatz); return; }
  img.onerror = null;
  const bild = img.closest && img.closest(".bild");
  if (bild && bild.dataset.k && !bild.closest("#d-info")) {
    FOTO_KAPUTT[bild.dataset.k] = Date.now();
    // Bildserver, die aus Europa nicht antworten: ab 2 Fehlern alle Autos dieses Servers verstecken
    const host = fotoHost(img.getAttribute("src"));
    if (host) {
      FOTO_HOST_FEHLER[host] = (FOTO_HOST_FEHLER[host] || 0) + 1;
      if (FOTO_HOST_FEHLER[host] >= 2 && !FOTO_HOST_KAPUTT[host]) {
        FOTO_HOST_KAPUTT[host] = Date.now();
        try { localStorage.setItem("foto-host-kaputt", JSON.stringify(FOTO_HOST_KAPUTT)); } catch (e) {}
        clearTimeout(fotoFehler.t);
        fotoFehler.t = setTimeout(() => { if (NUR_MIT_FOTOS()) zeigen(); }, 1500);
      }
    }
    try { localStorage.setItem("foto-kaputt", JSON.stringify(FOTO_KAPUTT)); } catch (e) {}
    const art = bild.closest("article");
    if (art && NUR_MIT_FOTOS() && !art.querySelector(".reiter-leiste")) { art.classList.add("verschwindet"); setTimeout(() => art.remove(), 400); return; }
  }
  img.insertAdjacentHTML("afterend", KEIN_FOTO);
  img.remove();
}
// Bei jedem Besuch: Laden die Fotos der versteckten Autos inzwischen wieder?
setTimeout(() => {
  // Gesperrte Bildserver: je ein Foto neu testen – antwortet er wieder, sind seine Autos zurück
  Object.keys(FOTO_HOST_KAPUTT).forEach(host => {
    const a = (typeof AUTOS !== "undefined") && AUTOS.find(x => x.on && fotoHost(x.img) === host);
    if (!a) { delete FOTO_HOST_KAPUTT[host]; return; }
    const test = new Image();
    test.referrerPolicy = "no-referrer";
    test.onload = () => {
      if (test.naturalWidth <= 60) return;
      delete FOTO_HOST_KAPUTT[host];
      try { localStorage.setItem("foto-host-kaputt", JSON.stringify(FOTO_HOST_KAPUTT)); } catch (e) {}
      if (typeof meldung === "function") meldung("📷 Ein Bildserver antwortet wieder – seine Autos sind zurück");
      zeigen();
    };
    test.src = a.img;
  });
  try { localStorage.setItem("foto-host-kaputt", JSON.stringify(FOTO_HOST_KAPUTT)); } catch (e) {}
  const pruefen = Object.keys(FOTO_KAPUTT).slice(0, 150);
  let offen = pruefen.length, wieder = 0;
  pruefen.forEach(k => {
    const a = (typeof AUTOS !== "undefined") && AUTOS.find(x => x.k === k);
    if (!a || !a.img) { delete FOTO_KAPUTT[k]; offen--; return; }
    const test = new Image();
    test.referrerPolicy = "no-referrer";
    test.onload = () => { if (test.naturalWidth > 60) { delete FOTO_KAPUTT[k]; wieder++; } fertig(); };
    test.onerror = fertig;
    test.src = a.img;
  });
  function fertig() {
    if (--offen > 0) return;
    try { localStorage.setItem("foto-kaputt", JSON.stringify(FOTO_KAPUTT)); } catch (e) {}
    if (wieder && typeof meldung === "function") meldung(`📷 ${wieder} Autos haben wieder Fotos – sie erscheinen beim nächsten Laden`);
  }
}, 4000);

// ---- Fotogalerie ----
let gFotos = [], gNr = 0;
function galerie(nr) {
  gNr = (nr + gFotos.length) % gFotos.length;
  $("g-bild").src = gFotos[gNr];
  $("g-text").textContent = `${gNr + 1} / ${gFotos.length}`;
}
function neuZeichnen(art) {
  const gr = +art.dataset.gr;
  const neu = document.createElement("div");
  neu.innerHTML = gruppenKarte(SICHTBAR.get(gr));
  art.replaceWith(neu.firstElementChild);
}
$("liste").addEventListener("click", e => {
  const s = e.target.closest(".stern");
  if (s) {
    e.stopPropagation();
    const k = s.dataset.merk, a = AUTOS.find(x => x.k === k);
    if (MERK[k]) delete MERK[k];
    else MERK[k] = {t: new Date().toISOString(), p: a ? a.e : null, n: ""};
    merkSichern();
    neuZeichnen(s.closest("article"));
    return;
  }
  const r = e.target.closest(".reiter");
  if (r) {
    const art = r.closest("article"), gr = +art.dataset.gr;
    AKTIV[gr] = r.dataset.k;
    const neu = document.createElement("div");
    neu.innerHTML = gruppenKarte(SICHTBAR.get(gr));
    const leisteLinks = art.querySelector(".reiter-leiste").scrollLeft;
    art.replaceWith(neu.firstElementChild);
    const ersetzt = document.querySelector(`article[data-gr="${gr}"] .reiter-leiste`);
    if (ersetzt) ersetzt.scrollLeft = leisteLinks;
    return;
  }
  if (e.target.closest("a, button, summary, details, input, textarea, select, label")) return;
  const art = e.target.closest("article"); if (!art) return;
  const b = e.target.closest(".bild") || art.querySelector(".bild");
  const k = b && b.dataset.k;
  const a = AUTOS.find(x => x.k === k);
  if (a) detailOeffnen(a);
});

// ---- Preis-Hinweis direkt unter dem Preis ----
function preisHinweis(a) {
  const pa = preisAenderung(a);
  if (!pa) return "";
  const runter = pa.diff < 0;
  return `<div class="preis-hinweis ${runter ? "runter" : "hoch"}${pa.neu ? " frisch" : ""}" title="Erster Preis → jetzt">` +
    `${runter ? "📉 günstiger" : "📈 teurer"}: ${runter ? "−" : "+"}${zahl(Math.abs(pa.diff))} ${esc(a.w)} (${pa.prozent > 0 ? "+" : ""}${pa.prozent} %)` +
    ` · seit ${datum(pa.seit)}${pa.neu ? " · <b>neu für dich</b>" : ""}</div>`;
}

// ---- Hinweis oben: Was ist seit dem letzten Besuch passiert? ----
function besuchHinweis() {
  let box = document.getElementById("besuch-box");
  if (!box) {
    if (!$("info").insertAdjacentHTML) return;
    $("info").insertAdjacentHTML("afterend", `<div class="besuch-box" id="besuch-box" hidden></div>`);
    box = document.getElementById("besuch-box");
    box.addEventListener("click", e => {
      const b = e.target.closest("[data-status]"); if (!b) return;
      $("f-status").value = b.dataset.status; zeigen();
      $("liste").scrollIntoView({behavior: "smooth"});
    });
  }
  if (!BESUCH) { box.hidden = true; return; }
  const neu = AUTOS.filter(istNeuSeitBesuch).length;
  const pa = AUTOS.filter(a => a.on).map(preisAenderung).filter(x => x && x.neu);
  const runter = pa.filter(x => x.diff < 0).length, hoch = pa.filter(x => x.diff > 0).length;
  const teile = [neu && `<button type="button" data-status="seit-besuch">✨ ${zahl(neu)} neue Autos</button>`,
    runter && `<button type="button" data-status="billiger">📉 ${runter} günstiger</button>`,
    hoch && `<button type="button" data-status="teurer">📈 ${hoch} teurer</button>`].filter(Boolean);
  box.hidden = !teile.length;
  box.innerHTML = `<span>Seit deinem letzten Besuch (${new Date(BESUCH).toLocaleString("de-DE", {day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit"})} Uhr):</span> ${teile.join(" ")}`;
}

// ---- Top-Schnäppchen: die besten Angebote im Vergleich zum Markt ----
function topSchnaeppchen() {
  if (!$("liste").insertAdjacentHTML) return;
  const top = AUTOS.filter(a => a.on && !AUSGEBLENDET[a.k] && hatFotos(a) && a.ab != null && a.ab <= -SCHN && a.e && a.img)
    .sort((x, y) => x.ab - y.ab).filter((a, i, l) => l.findIndex(b => b.gr === a.gr) === i).slice(0, 8);
  if (top.length < 2) return;
  $("liste").insertAdjacentHTML("beforebegin", `<details class="top-box" open><summary>🏆 Top-Schnäppchen gerade (${top.length}) <small>– am günstigsten im Vergleich zu ähnlichen Autos</small></summary>
    <div class="top-leiste">${top.map(a => `<button type="button" class="top-karte" data-top="${esc(a.k)}">
      <img loading="lazy" src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">
      <span class="top-prozent">🟢 Markt ≈ ${zahl(a.mw)} €</span>
      <b>${zahl(a.e)} €</b><small>${a.j || ""} · ${a.km != null ? zahl(a.km) + " km" : "km ?"} · ${FLAGGE[a.la] || ""} ${esc(a.la)}</small>
      <small>${esc(a.z)}</small></button>`).join("")}</div></details>`);
  document.querySelector(".top-leiste").addEventListener("click", e => {
    const b = e.target.closest("[data-top]"); if (!b) return;
    const a = AUTOS.find(x => x.k === b.dataset.top); if (a) detailOeffnen(a);
  });
}

// ---- Vergleichen (bis zu 4 Autos nebeneinander) ----
const VGL_SCHLUESSEL = "vergleich-" + PROF;
let VGL = [];
try { VGL = JSON.parse(localStorage.getItem(VGL_SCHLUESSEL) || "[]").filter(k => AUTOS.some(a => a.k === k)); } catch (e) {}
function vglSichern() {
  try { localStorage.setItem(VGL_SCHLUESSEL, JSON.stringify(VGL)); } catch (e) {}
  document.querySelectorAll("[data-vgl]").forEach(b => {
    const an = VGL.includes(b.dataset.vgl);
    b.classList.toggle("an", an); b.textContent = an ? "✓ Im Vergleich" : "⚖ Vergleichen";
  });
  vglLeiste();
}
function vglLeiste() {
  let l = document.getElementById("vgl-leiste");
  if (!l) {
    if (!document.body.insertAdjacentHTML) return;
    document.body.insertAdjacentHTML("beforeend", `<div class="vgl-leiste" id="vgl-leiste" hidden></div>`);
    l = document.getElementById("vgl-leiste");
    l.addEventListener("click", e => {
      if (e.target.closest(".vgl-zeigen")) vglZeigen();
      if (e.target.closest(".vgl-leeren")) { VGL = []; vglSichern(); }
    });
  }
  l.hidden = !VGL.length;
  l.innerHTML = `⚖ <b>${VGL.length}</b> von 4 im Vergleich <button type="button" class="vgl-zeigen">Vergleichen</button><button type="button" class="vgl-leeren">✕</button>`;
}
function vglZeigen() {
  const autos = VGL.map(k => AUTOS.find(a => a.k === k)).filter(Boolean);
  if (!autos.length) return;
  const best = (feld, klein = true) => {
    const w = autos.map(a => a[feld]).filter(x => x != null);
    return w.length > 1 ? (klein ? Math.min(...w) : Math.max(...w)) : null;
  };
  autos.forEach(a => { const r = empfehlung(a); a._ep = r.punkte; a._eg = r.gruende; });
  const bp = best("e"), bdp = best("dp"), bkm = best("km"), bj = best("j", false), bd = best("d"), bab = best("ab"), bep = best("_ep", false);
  // Fazit: wer hat in den wichtigen Zeilen am häufigsten den besten Wert?
  const siege = new Map(autos.map(a => [a.k, []]));
  [["dp", bdp, "günstigster Gesamtpreis"], ["ab", bab, "bester Preis im Vergleich zum Markt"], ["km", bkm, "wenigste Kilometer"],
   ["j", bj, "jüngstes Baujahr"], ["_ep", bep, "beste Gesamtbewertung"]]
    .forEach(([f, w, text]) => { if (w != null) autos.filter(a => a[f] === w).forEach(a => siege.get(a.k).push(text)); });
  const mehrAusst = autos.map(a => a.au.length), maxAu = Math.max(...mehrAusst);
  if (autos.length > 1 && maxAu > Math.min(...mehrAusst)) autos.filter(a => a.au.length === maxAu).forEach(a => siege.get(a.k).push("meiste Ausstattung"));
  const sieger = [...autos].sort((x, y) => y._ep - x._ep)[0];
  const mk = (a, feld) => ((a.mk || {})[feld] || []).map(x => esc(x[0]));
  const alleAusst = [...new Set(autos.flatMap(a => a.au))].sort();
  const wertMap = new Map(ausstWert().map(x => [x.n, x.wert]));
  const zelle = (a, wert, feld, bestWert) => `<td class="${bestWert != null && a[feld] === bestWert ? "vgl-best" : ""}">${wert}</td>`;
  const zeilen = [
    ["", a => `<td><img src="${esc(a.img || "")}" alt="" referrerpolicy="no-referrer" onerror="this.style.display='none'"><div class="vgl-titel">${esc(a.t)}</div></td>`],
    ["Preis", a => zelle(a, a.e ? `${zahl(a.e)} €` : "?", "e", bp)],
    [`Fertig ${ZIEL_KURZ}`, a => zelle(a, a.dp ? `${zahl(a.dp)} €${IN_CH ? `<br><small>≈ ${zahl(chf(a.dp))} CHF</small>` : ""}` : "?", "dp", bdp)],
    ["Preis-Ampel", a => zelle(a, ({g: "🟢 günstig", f: "🟡 fair", t: "🔴 teuer", "?": "⚠️ prüfen", i: "🚢 Import"})[a.pa] || "–", "ab", bab)],
    ["Preisänderung", a => { const pa = preisAenderung(a); return `<td>${pa ? `${pa.diff < 0 ? "📉 −" : "📈 +"}${zahl(Math.abs(pa.diff))} ${esc(a.w)}` : "–"}</td>`; }],
    ["Baujahr", a => zelle(a, a.j || "?", "j", bj)],
    ["Kilometer", a => zelle(a, a.km != null ? zahl(a.km) : "?", "km", bkm)],
    ["Zustand", a => `<td>${esc(a.z)}</td>`],
    ["Variante", a => `<td>${esc(a.va || "")}</td>`],
    ["Getriebe", a => `<td>${esc(a.ge || a.g || "?")}</td>`],
    ["Farbe", a => `<td>${esc(a.f || a.fa || "?")}</td>`],
    ["Leistung", a => `<td>${a.ps ? a.ps + " PS" : "?"}</td>`],
    ["Standort", a => `<td>${FLAGGE[a.la] || ""} ${esc(a.la)}${a.o ? "<br><small>" + esc(a.o) + "</small>" : ""}</td>`],
    ["Entfernung", a => zelle(a, a.d != null ? `${zahl(a.d)} km` : "–", "d", bd)],
    ["Klima / Hafen", a => { const h = herkunft(a); return `<td>${h.g.length ? h.g.map(x => `<small class="${x[0] > 0 ? "gruen" : "rot"}">${esc(x[1].split(" – ")[0])}</small>`).join("<br>") : "–"}</td>`; }],
    ["Sicher richtiges Modell?", a => `<td>${a.c5 === "sicher" ? "✔ sicher" : "❔ wahrscheinlich"}</td>`],
    ["🏆 Bewertung", a => zelle(a, `<b>${a._ep}</b>/100`, "_ep", bep)],
    ...(alleAusst.length ? [["<span class='vgl-abschnitt'>✅ Ausstattung</span>", () => `<td></td>`.repeat(1)]] : []),
    ...alleAusst.map(n => [esc(n) + ((BEGEHRT[n] || [0])[0] > 0 ? ` <small class="gruen">${"★".repeat(Math.min(5, Math.ceil(BEGEHRT[n][0] / 2)))}</small>` : (BEGEHRT[n] || [0])[0] < 0 ? ` <small class="rot">Umbau</small>` : ""),
      a => a.au.includes(n) ? `<td class="vgl-ja">✔</td>` : `<td class="vgl-nein">–</td>`]),
    ["⚠️ Mängel laut Inserat", a => `<td>${mk(a, "ma").join("<br>") || "<span class='klein'>keine genannt</span>"}</td>`],
    ["🔧 Erneuert", a => `<td>${mk(a, "re").join("<br>") || "–"}</td>`],
    ["👍 Pluspunkte", a => `<td>${mk(a, "pl").join("<br>") || "–"}</td>`],
    ["Fotos", a => `<td>${a.fz || (a.fo || []).length}</td>`],
    ["Online seit", a => `<td>${a.os ? datum(a.os) : datum(a.gef)}</td>`],
    ["Quelle", a => `<td>${esc(a.q)}</td>`],
    ["", a => `<td><a class="k1" href="${esc(a.l)}" target="_blank" rel="noopener">Inserat öffnen</a>
      <button type="button" class="k3 vgl-raus" data-raus="${esc(a.k)}">entfernen</button></td>`],
  ];
  let p = document.getElementById("vgl-popup");
  if (!p) {
    document.body.insertAdjacentHTML("beforeend", `<div class="vgl-popup" id="vgl-popup"><div class="vgl-fenster">
      <button type="button" class="hp-zu vgl-zu" aria-label="Schließen">✕</button><h3>⚖ Vergleich</h3><div class="vgl-tabelle" id="vgl-tabelle"></div></div></div>`);
    p = document.getElementById("vgl-popup");
    p.addEventListener("click", e => {
      if (e.target === p || e.target.closest(".vgl-zu")) { p.hidden = true; document.body.style.overflow = ""; return; }
      const r = e.target.closest("[data-raus]");
      if (r) { VGL = VGL.filter(k => k !== r.dataset.raus); vglSichern(); VGL.length ? vglZeigen() : (p.hidden = true, document.body.style.overflow = ""); }
    });
  }
  document.getElementById("vgl-tabelle").innerHTML = `<table>${zeilen.map(([name, f]) =>
    `<tr><th>${name}</th>${autos.map(f).join("")}</tr>`).join("")}</table><p class="vgl-info">Grün = bester Wert in der Zeile.</p>`;
  if (autos.length > 1) document.getElementById("vgl-tabelle").insertAdjacentHTML("afterbegin", `<div class="vgl-fazit">
    <b>Fazit:</b> Insgesamt am stärksten ist <b>${esc(sieger.t)}</b> (${sieger._ep}/100).
    <ul>${autos.map(a => `<li><b>${esc(a.t)}</b>: ${siege.get(a.k).length ? siege.get(a.k).join(", ") : "nirgends vorne"}` +
      ` <span class="klein">– wichtigster Punkt: ${a._eg[0] ? a._eg[0][1].replace(/<[^>]+>/g, "") : "–"}</span></li>`).join("")}</ul></div>`);
  p.hidden = false;
  document.body.style.overflow = "hidden";
}

// ---- Teilen (iPhone: WhatsApp, iMessage …; sonst Link kopieren) ----
function meldung(text) {
  let m = document.getElementById("meldung");
  if (!m) { document.body.insertAdjacentHTML("beforeend", `<div class="meldung" id="meldung"></div>`); m = document.getElementById("meldung"); }
  m.textContent = text; m.classList.add("sichtbar");
  clearTimeout(meldung.t); meldung.t = setTimeout(() => m.classList.remove("sichtbar"), 2500);
}
function autoLink(a) {
  return `${location.origin}${location.pathname}#p=${PROF}&a=${encodeURIComponent(a.k)}`;
}
async function teilen(a) {
  const preis = a.p ? `${zahl(a.p)} ${a.w}` : "Preis auf Anfrage";
  const text = `🚗 ${a.t} – ${preis}${a.j ? ", " + a.j : ""}${a.km != null ? ", " + zahl(a.km) + " km" : ""}, ${a.la}${a.o ? " (" + a.o + ")" : ""}`;
  const url = autoLink(a);
  try {
    if (navigator.share) { await navigator.share({title: a.t, text, url}); return; }
    await navigator.clipboard.writeText(`${text}\n${url}`);
    meldung("📋 Link kopiert – jetzt einfügen und verschicken");
  } catch (e) {
    if (e && e.name === "AbortError") return;
    prompt("Link zum Kopieren:", url);
  }
}
document.addEventListener("click", e => {
  const v = e.target.closest("[data-vgl]");
  if (v) {
    e.stopPropagation();
    const k = v.dataset.vgl;
    if (VGL.includes(k)) VGL = VGL.filter(x => x !== k);
    else if (VGL.length >= 4) { meldung("Höchstens 4 Autos – erst eins aus dem Vergleich nehmen"); return; }
    else VGL.push(k);
    vglSichern();
    if (VGL.length >= 2 && !VGL.includes(k)) return;
    meldung(VGL.includes(k) ? (VGL.length >= 2 ? "Im Vergleich – unten auf „Vergleichen“ tippen" : "Im Vergleich – noch ein Auto auswählen") : "Aus dem Vergleich genommen");
    return;
  }
  const s = e.target.closest("[data-teilen]");
  if (s) { e.stopPropagation(); const a = AUTOS.find(x => x.k === s.dataset.teilen); if (a) teilen(a); }
});
vglLeiste();

// ================= Empfehlungen & wieder eingestellte Autos =================
var ANSICHT = "liste", GEFILTERT = [], EMPF_MIT_FILTER = false;
try { EMPF_MIT_FILTER = localStorage.getItem("empf-filter") === "1"; } catch (e) {}
document.addEventListener("change", e => {
  if (e.target && e.target.id === "empf-filter") {
    EMPF_MIT_FILTER = e.target.checked;
    try { localStorage.setItem("empf-filter", EMPF_MIT_FILTER ? "1" : "0"); } catch (x) {}
    empfZeichnen();
  }
});
try { ANSICHT = localStorage.getItem("ansicht-" + PROF) || "liste"; } catch (e) {}
const median = w => {
  if (!w.length) return null;
  const s = [...w].sort((x, y) => x - y), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

// ---- Herkunft: Winter/Salz (Rostgefahr) und Nähe zum Verschiffungshafen ----
const US_NAMEN = {"alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA", "colorado": "CO",
  "connecticut": "CT", "delaware": "DE", "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID", "illinois": "IL",
  "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
  "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS", "missouri": "MO", "montana": "MT",
  "nebraska": "NE", "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
  "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA",
  "rhode island": "RI", "south carolina": "SC", "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT",
  "vermont": "VT", "virginia": "VA", "washington": "WA", "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY"};
const US_SALZ_STARK = new Set("ME NH VT MA RI CT NY NJ PA OH MI IN IL WI MN IA WV ND SD NE".split(" "));
const US_SALZ_MITTEL = new Set("MD DE DC KY MO KS CO UT ID MT WY VA AK".split(" "));
const US_SONNE = new Set("FL GA AL MS LA TX AZ NM NV CA SC HI".split(" "));
const US_HAFEN = new Set("NJ NY MD GA FL SC TX VA DE".split(" "));        // Ostküste/Golf: Autofrachter nach Europa (Newark, Baltimore, Savannah, Jacksonville, Houston …)
const US_WEIT = new Set("AZ NV UT CO NM ID MT WY ND SD NE KS OK MN IA MO AR".split(" "));
const US_WEST = new Set("CA WA OR".split(" "));
const SCHNEE_LAENDER = new Set(["Schweden", "Norwegen", "Finnland", "Estland", "Lettland", "Litauen"]);
const SONNE_LAENDER = new Set(["Spanien", "Portugal", "Italien", "Griechenland", "Malta", "Zypern", "Australien"]);
const JP_SCHNEE = /hokkaido|aomori|akita|iwate|yamagata|niigata|toyama|ishikawa|fukui|nagano/i;

function usStaat(o) {
  const teile = (o || "").split(/[,(]/).map(x => x.replace(/[)\s]+$/, "").trim()).filter(Boolean);
  const letzt = (teile[teile.length - 1] || "");
  if (/^[A-Z]{2}$/.test(letzt)) return letzt;
  return US_NAMEN[letzt.toLowerCase()] || "";
}
// Liefert Plus-/Minuspunkte und eine kurze Beschreibung für Karte und Vergleich
function herkunft(a) {
  const g = [];
  let kurz = "";
  if (a.la === "USA") {
    const s = usStaat(a.o);
    if (!s) return {g, kurz};
    if (US_SALZ_STARK.has(s)) { g.push([-4, `❄️ Aus ${s} – viel Schnee und Streusalz: Unterboden, Rahmen und Bremsleitungen auf Rost prüfen (Corvettes sind dort aber oft nur Sommerautos)`]); kurz = "❄️ Salz-Region"; }
    else if (US_SALZ_MITTEL.has(s)) { g.push([-2, `🌨 Aus ${s} – gelegentlich Schnee und Salz: Unterboden prüfen`]); kurz = "🌨 etwas Winter"; }
    else if (US_SONNE.has(s)) { g.push([4, `☀️ Aus ${s} – kaum Schnee, kein Streusalz: geringe Rostgefahr`]); kurz = "☀️ Sonnenstaat"; }
    if (US_HAFEN.has(s)) { g.push([3, `⚓ ${s} liegt an der Ostküste/am Golf – kurzer Weg zum Verschiffungshafen, günstiger und schneller Transport nach Europa`]); kurz += (kurz ? " · " : "") + "⚓ hafennah"; }
    else if (US_WEST.has(s)) { g.push([-1, `🚢 Westküste (${s}) – längerer Seeweg nach Europa (ca. 300–600 € mehr)`]); kurz += (kurz ? " · " : "") + "🚢 Westküste"; }
    else if (US_WEIT.has(s)) { g.push([-2, `🚛 ${s} liegt weit von den Häfen – Landtransport zur Küste ca. 800–1.500 $ extra`]); kurz += (kurz ? " · " : "") + "🚛 weit vom Hafen"; }
  } else if (a.la === "Kanada") {
    const p = ((a.o || "").split(",").pop() || "").trim().toUpperCase();
    if (p === "BC") { g.push([1, "🌧 British Columbia (Küste) – milde Winter, wenig Salz"]); kurz = "🌧 mildes Klima"; }
    else { g.push([-4, `❄️ Aus Kanada${p ? " (" + p + ")" : ""} – lange Winter mit viel Streusalz: Rostprüfung wichtig`]); kurz = "❄️ Salz-Region"; }
  } else if (a.la === "Japan" && JP_SCHNEE.test(a.o || "")) {
    g.push([-2, "❄️ Aus einer Schneeregion Japans – Unterboden prüfen"]); kurz = "❄️ Schneeregion";
  } else if (SCHNEE_LAENDER.has(a.la)) {
    g.push([-1, `🌨 ${a.la}: Winter mit Salz – meist aber Sommerauto, Unterboden kurz prüfen`]); kurz = "🌨 Winterland";
  } else if (SONNE_LAENDER.has(a.la)) {
    g.push([2, `☀️ ${a.la}: mildes Klima, kaum Salz – geringe Rostgefahr`]); kurz = "☀️ mildes Klima";
  }
  return {g, kurz};
}

// Hinweis auf der Karte: dieses Auto war schon einmal inseriert
function wiederHinweis(a) {
  let t = "";
  if (a.wd) {
    const w = a.wd, gleich = w.w === a.w && w.p && a.p;
    const diff = gleich ? a.p - w.p : (a.e && w.e ? a.e - w.e : null), wae = gleich ? a.w : "€";
    t += `<div class="wieder-hinweis" title="${w.s ? "Gleiche Fahrgestellnummer (VIN)" : "Gleiches Baujahr, gleicher km-Stand, gleiche Farbe und gleicher Ort/Verkäufer"}">🔁 ${w.s ? "Schon mal inseriert" : "Vermutlich schon mal inseriert"}: ` +
      `vorher <b>${w.p ? zahl(w.p) + " " + esc(w.w) : "?"}</b> auf ${esc(w.q)} (bis ${datum(w.off)})` +
      (diff ? ` · jetzt <b class="${diff < 0 ? "gruen" : "rot"}">${diff < 0 ? "−" : "+"}${zahl(Math.abs(diff))} ${esc(wae)}</b>` : diff === 0 ? " · gleicher Preis" : "") + `</div>`;
  }
  if (a.ub && a.ub.length) {
    const [weg, wieder] = a.ub[a.ub.length - 1];
    t += `<div class="wieder-hinweis">⏸ War zwischendurch offline (${datum(weg) || "?"} – ${datum(wieder)}) und ist wieder da</div>`;
  }
  return t;
}

// Wie begehrt ist eine Werks-Ausstattung? [Punkte, Erklärung] – Nachrüst-Umbauten geben Minus.
const BEGEHRT_ALLE = {
  c5: {
    "Z51-Paket": [9, "Z51-Sportfahrwerk ab Werk – bei C5-Fans sehr gesucht"],
    "Head-up-Display": [7, "HUD – eines der beliebtesten C5-Extras"],
    "Sportsitze": [5, "Sportsitze mit mehr Seitenhalt – gesucht"],
    "Magnetic Ride (F55)": [5, "Magnetic Ride (F55, ab 2003) – selten und begehrt"],
    "Commemorative Edition": [6, "Commemorative Edition (2004) – limitiertes Sondermodell"],
    "50th Anniversary": [4, "50th Anniversary (2003) – Sondermodell"],
    "Pace Car": [4, "Pace-Car-Edition – Sammlerstück"],
    "Originalzustand/Sammler": [5, "Originalzustand / erste Hand – für Liebhaber wichtig"],
    "Glasdach": [2, "Glasdach (Targa) – nett"],
    "Navigation": [0, ""],
  },
  c6: {
    "Z51-Paket": [10, "Z51-Paket (Fahrwerk, Bremsen, Kühlung, Übersetzung) – bei C6-Käufern extrem gefragt"],
    "Head-up-Display": [7, "HUD – sehr beliebt"],
    "Sportsitze": [6, "Sportsitze (2LT/3LT) – gesucht"],
    "3LT/4LT-Paket": [6, "3LT/4LT – volle Ausstattung (Leder, Memory, HUD, Bose …)"],
    "2LT-Paket": [3, "2LT – gute Ausstattung"],
    "Klappenauspuff (NPP)": [6, "Klappenauspuff NPP (ab 2009) – sehr gesucht wegen Sound"],
    "Magnetic Ride (F55)": [5, "Magnetic Ride (F55) – adaptives Fahrwerk"],
    "Originalzustand/Sammler": [4, "Originalzustand / erste Hand"],
    "Glasdach": [2, "Glasdach (Targa)"],
    "Pace Car": [3, "Pace-Car-Edition"],
    "Navigation": [1, "Navi – heute kaum noch wichtig"],
  },
  c7z06: {
    "Z07-Paket": [10, "Z07 (Michelin Cup 2, Keramikbremsen, Aero) – das begehrteste Z06-Paket"],
    "Competition-Sitze": [7, "Competition-Sitze – sehr gefragt"],
    "Carbon-Keramik-Bremsen": [4, "Carbon-Keramik-Bremsen"],
    "Carbon-Aero-Paket": [4, "Carbon-Aero (Splitter, Spoiler)"],
    "Performance Data Recorder": [3, "Performance Data Recorder"],
    "Napa-Leder": [3, "Napa-Leder (3LZ)"],
    "Wildleder/Mikrofaser": [3, "Wildleder/Mikrofaser-Innenraum"],
    "Sondermodell": [5, "Sondermodell (z. B. C7.R Edition)"],
    "Head-up-Display": [3, "HUD"],
    "Sitzbelüftung": [2, "Sitzbelüftung"],
    "Carbon-Dach": [2, "Carbon-Dach"],
    "Navigation": [1, ""],
  },
  s6c7: {
    "Sportdifferenzial": [6, "Sportdifferenzial – beim S4/S5 sehr gesucht"],
    "S-Sportsitze / Schalensitze": [5, "Schalen-/S-Sportsitze"],
    "Bang & Olufsen": [4, "Bang & Olufsen Soundsystem"],
    "Matrix-LED": [3, "Matrix-LED-Scheinwerfer"],
    "Virtual Cockpit": [3, "Virtual Cockpit"],
    "Head-up-Display": [3, "Head-up-Display"],
    "Luftfahrwerk / adaptiv": [3, "Adaptives Fahrwerk / Luftfahrwerk"],
    "Keramikbremse": [6, "Keramikbremse – selten"],
    "Dynamiklenkung": [2, "Dynamiklenkung"],
    "Panoramadach / Schiebedach": [3, "Glas-/Schiebedach"],
    "Standheizung": [4, "Standheizung"],
    "Abstandstempomat (ACC)": [2, "Abstandstempomat (ACC)"],
    "Nachtsicht": [2, "Nachtsicht-Assistent"],
    "Carbon-Paket": [2, "Carbon-Teile"],
    "Black Edition / Competition": [3, "Sondermodell (Black Edition / Competition / Plus)"],
    "Anhängerkupplung": [1, "Anhängerkupplung"],
    "Scheckheft / Service lückenlos": [5, "Scheckheftgepflegt"],
    "Unfallfrei": [3, "Unfallfrei laut Inserat"],
  },
  s4b8: {
    "Sportdifferenzial": [6, "Sportdifferenzial – beim S4/S5 sehr gesucht"],
    "S-Sportsitze / Schalensitze": [5, "Schalen-/S-Sportsitze"],
    "Bang & Olufsen": [4, "Bang & Olufsen Soundsystem"],
    "Matrix-LED": [3, "Matrix-LED-Scheinwerfer"],
    "Virtual Cockpit": [3, "Virtual Cockpit"],
    "Head-up-Display": [3, "Head-up-Display"],
    "Luftfahrwerk / adaptiv": [3, "Adaptives Fahrwerk / Luftfahrwerk"],
    "Keramikbremse": [6, "Keramikbremse – selten"],
    "Dynamiklenkung": [2, "Dynamiklenkung"],
    "Panoramadach / Schiebedach": [3, "Glas-/Schiebedach"],
    "Standheizung": [4, "Standheizung"],
    "Abstandstempomat (ACC)": [2, "Abstandstempomat (ACC)"],
    "Nachtsicht": [2, "Nachtsicht-Assistent"],
    "Carbon-Paket": [2, "Carbon-Teile"],
    "Black Edition / Competition": [3, "Sondermodell (Black Edition / Competition / Plus)"],
    "Anhängerkupplung": [1, "Anhängerkupplung"],
    "Scheckheft / Service lückenlos": [5, "Scheckheftgepflegt"],
    "Unfallfrei": [3, "Unfallfrei laut Inserat"],
  },
  s4b9: {
    "Sportdifferenzial": [6, "Sportdifferenzial – beim S4/S5 sehr gesucht"],
    "S-Sportsitze / Schalensitze": [5, "Schalen-/S-Sportsitze"],
    "Bang & Olufsen": [4, "Bang & Olufsen Soundsystem"],
    "Matrix-LED": [3, "Matrix-LED-Scheinwerfer"],
    "Virtual Cockpit": [3, "Virtual Cockpit"],
    "Head-up-Display": [3, "Head-up-Display"],
    "Luftfahrwerk / adaptiv": [3, "Adaptives Fahrwerk / Luftfahrwerk"],
    "Keramikbremse": [6, "Keramikbremse – selten"],
    "Dynamiklenkung": [2, "Dynamiklenkung"],
    "Panoramadach / Schiebedach": [3, "Glas-/Schiebedach"],
    "Standheizung": [4, "Standheizung"],
    "Abstandstempomat (ACC)": [2, "Abstandstempomat (ACC)"],
    "Nachtsicht": [2, "Nachtsicht-Assistent"],
    "Carbon-Paket": [2, "Carbon-Teile"],
    "Black Edition / Competition": [3, "Sondermodell (Black Edition / Competition / Plus)"],
    "Anhängerkupplung": [1, "Anhängerkupplung"],
    "Scheckheft / Service lückenlos": [5, "Scheckheftgepflegt"],
    "Unfallfrei": [3, "Unfallfrei laut Inserat"],
  },
  s5_8t: {
    "Sportdifferenzial": [6, "Sportdifferenzial – beim S4/S5 sehr gesucht"],
    "S-Sportsitze / Schalensitze": [5, "Schalen-/S-Sportsitze"],
    "Bang & Olufsen": [4, "Bang & Olufsen Soundsystem"],
    "Matrix-LED": [3, "Matrix-LED-Scheinwerfer"],
    "Virtual Cockpit": [3, "Virtual Cockpit"],
    "Head-up-Display": [3, "Head-up-Display"],
    "Luftfahrwerk / adaptiv": [3, "Adaptives Fahrwerk / Luftfahrwerk"],
    "Keramikbremse": [6, "Keramikbremse – selten"],
    "Dynamiklenkung": [2, "Dynamiklenkung"],
    "Panoramadach / Schiebedach": [3, "Glas-/Schiebedach"],
    "Standheizung": [4, "Standheizung"],
    "Abstandstempomat (ACC)": [2, "Abstandstempomat (ACC)"],
    "Nachtsicht": [2, "Nachtsicht-Assistent"],
    "Carbon-Paket": [2, "Carbon-Teile"],
    "Black Edition / Competition": [3, "Sondermodell (Black Edition / Competition / Plus)"],
    "Anhängerkupplung": [1, "Anhängerkupplung"],
    "Scheckheft / Service lückenlos": [5, "Scheckheftgepflegt"],
    "Unfallfrei": [3, "Unfallfrei laut Inserat"],
  },
  s5b9: {
    "Sportdifferenzial": [6, "Sportdifferenzial – beim S4/S5 sehr gesucht"],
    "S-Sportsitze / Schalensitze": [5, "Schalen-/S-Sportsitze"],
    "Bang & Olufsen": [4, "Bang & Olufsen Soundsystem"],
    "Matrix-LED": [3, "Matrix-LED-Scheinwerfer"],
    "Virtual Cockpit": [3, "Virtual Cockpit"],
    "Head-up-Display": [3, "Head-up-Display"],
    "Luftfahrwerk / adaptiv": [3, "Adaptives Fahrwerk / Luftfahrwerk"],
    "Keramikbremse": [6, "Keramikbremse – selten"],
    "Dynamiklenkung": [2, "Dynamiklenkung"],
    "Panoramadach / Schiebedach": [3, "Glas-/Schiebedach"],
    "Standheizung": [4, "Standheizung"],
    "Abstandstempomat (ACC)": [2, "Abstandstempomat (ACC)"],
    "Nachtsicht": [2, "Nachtsicht-Assistent"],
    "Carbon-Paket": [2, "Carbon-Teile"],
    "Black Edition / Competition": [3, "Sondermodell (Black Edition / Competition / Plus)"],
    "Anhängerkupplung": [1, "Anhängerkupplung"],
    "Scheckheft / Service lückenlos": [5, "Scheckheftgepflegt"],
    "Unfallfrei": [3, "Unfallfrei laut Inserat"],
  },
  bmw5f: {
    "M Sportpaket": [8, "M Sportpaket – beim 5er mit Abstand am gefragtesten"],
    "M Performance": [3, "M-Performance-Teile"],
    "Head-up-Display": [4, "Head-up-Display"],
    "Bowers & Wilkins": [5, "Bowers & Wilkins Soundsystem – selten"],
    "Harman Kardon": [2, "Harman Kardon Soundsystem"],
    "Standheizung": [4, "Standheizung"],
    "Panoramadach / Schiebedach": [3, "Glas-/Schiebedach"],
    "Soft-Close": [2, "Soft-Close-Türen"],
    "Komfortsitze": [3, "Komfortsitze"],
    "Sitzbelüftung": [2, "Sitzbelüftung"],
    "Integral-Aktivlenkung": [3, "Integral-Aktivlenkung"],
    "Adaptives Fahrwerk": [3, "Adaptives Fahrwerk"],
    "Driving Assistant Plus / ACC": [2, "Abstandstempomat (ACC)"],
    "Nachtsicht": [2, "Nachtsicht-Assistent"],
    "Anhängerkupplung": [1, "Anhängerkupplung"],
    "Scheckheft / Service lückenlos": [5, "Scheckheftgepflegt – beim BMW wichtig"],
    "Unfallfrei": [3, "Unfallfrei laut Inserat"],
  },
  bmw5g: {
    "M Sportpaket": [8, "M Sportpaket – beim 5er mit Abstand am gefragtesten"],
    "M Performance": [3, "M-Performance-Teile"],
    "Head-up-Display": [3, "Head-up-Display"],
    "Bowers & Wilkins": [5, "Bowers & Wilkins Soundsystem – selten"],
    "Harman Kardon": [2, "Harman Kardon Soundsystem"],
    "Standheizung": [4, "Standheizung"],
    "Panoramadach / Schiebedach": [3, "Glas-/Schiebedach"],
    "Soft-Close": [2, "Soft-Close-Türen"],
    "Komfortsitze": [3, "Komfortsitze"],
    "Sitzbelüftung": [2, "Sitzbelüftung"],
    "Integral-Aktivlenkung": [3, "Integral-Aktivlenkung"],
    "Adaptives Fahrwerk": [3, "Adaptives Fahrwerk"],
    "Laserlicht / Adaptive LED": [3, "Laser- bzw. adaptives LED-Licht"],
    "Driving Assistant Plus / ACC": [3, "Driving Assistant Professional / ACC"],
    "Nachtsicht": [2, "Nachtsicht-Assistent"],
    "Anhängerkupplung": [1, "Anhängerkupplung"],
    "Scheckheft / Service lückenlos": [5, "Scheckheftgepflegt – beim BMW wichtig"],
    "Unfallfrei": [3, "Unfallfrei laut Inserat"],
  },
  s197: {
    "Brembo / Track-Paket": [9, "Brembo-Bremsen / Track-Paket (u. a. 3.73-Achse, bessere Kühlung) – sehr gesucht"],
    "Recaro-Sitze": [8, "Recaro-Sitze – eines der begehrtesten Mustang-Extras"],
    "Performance Package": [8, "Performance Package (2013–14: Brembo, Torsen, Fahrwerk) – sehr gesucht"],
    "Laguna Seca": [8, "Boss 302 Laguna Seca – extrem selten (rund 750 Stück pro Jahr)"],
    "Sperrdifferenzial / 3.73": [4, "Kürzere 3.73-Achse / Sperrdifferenzial – spürbar mehr Durchzug"],
    "Shaker-Soundsystem": [2, "Shaker-Soundsystem"],
    "Xenon/HID": [2, "Xenon-Scheinwerfer (HID)"],
    "Leder (Premium)": [2, "Premium-Ausstattung mit Leder"],
    "Originalzustand/Sammler": [5, "Originalzustand / erste Hand – für Liebhaber wichtig"],
    "Glasdach": [1, "Glasdach"],
    "Navigation": [1, ""],
  },
};
BEGEHRT_ALLE.s550 = {
  "Performance Package": [8, "Performance Package (Brembo, Torsen 3.73, stärkere Kühlung) – sehr gesucht"],
  "Recaro-Sitze": [7, "Recaro-Sitze – sehr begehrt"],
  "MagneRide": [5, "MagneRide-Dämpfer (adaptives Fahrwerk)"],
  "Sperrdifferenzial / 3.73": [4, "Kürzere Achse / Sperrdifferenzial"],
  "Aktive Abgasanlage": [3, "Aktive Klappenauspuffanlage (Werk)"],
  "Shaker-Soundsystem": [2, "Shaker / B&O Soundsystem"],
  "Leder (Premium)": [2, "Premium-Ausstattung mit Leder"],
  "Navigation": [1, ""],
};
BEGEHRT_ALLE.bmw5d = BEGEHRT_ALLE.bmw5f;
BEGEHRT_ALLE.s4b5 = BEGEHRT_ALLE.s4b8;
BEGEHRT_ALLE.s7c7 = BEGEHRT_ALLE.s6c7;
const UMBAU_MINUS = {
  "Kompressor/Turbo": [-4, "Kompressor/Turbo nachgerüstet – nicht original, Haltbarkeit und Abnahme (TÜV/MFK) unklar"],
  "Umbau/Tuning": [-3, "Tuning/Umbau – nicht original, schwer einzuschätzen"],
};
const BEGEHRT = Object.assign({}, BEGEHRT_ALLE[PROF] || BEGEHRT_ALLE.c5, UMBAU_MINUS);
// Wie selten ist eine Ausstattung unter den Angeboten? (Anteil 0–1)
let ANTEIL = null;
function anteil(n) {
  if (!ANTEIL) {
    const on = AUTOS.filter(a => a.on);
    ANTEIL = {};
    on.forEach(a => a.au.forEach(x => ANTEIL[x] = (ANTEIL[x] || 0) + 1));
    Object.keys(ANTEIL).forEach(x => ANTEIL[x] /= Math.max(1, on.length));
    ANTEIL._schalter = on.filter(a => /schalt/i.test(a.ge || "")).length / Math.max(1, on.length);
  }
  return ANTEIL[n] || 0;
}

// Was ist eine Ausstattung am Markt wert? Abweichung zum Marktwert MIT vs. OHNE diese Ausstattung
let AUSST_WERT = null;
function ausstWert() {
  if (AUSST_WERT) return AUSST_WERT;
  const basis = AUTOS.filter(a => a.on && a.ab != null);
  const namen = [...new Set(basis.flatMap(a => a.au))].filter(n => n !== "Umbau/Tuning");
  AUSST_WERT = namen.map(n => {
    const mit = basis.filter(a => a.au.includes(n)), ohne = basis.filter(a => !a.au.includes(n));
    const gesenkt = AUTOS.filter(a => a.on && a.au.includes(n) && (preisAenderung(a) || {}).diff < 0).length;
    return {n, anzahl: mit.length, gesenkt,
            wert: mit.length >= 5 && ohne.length >= 5 ? Math.round(median(mit.map(a => a.ab)) - median(ohne.map(a => a.ab))) : null};
  }).filter(x => x.wert != null).sort((x, y) => y.wert - x.wert);
  return AUSST_WERT;
}
let KM_JAHR = null;
function kmUeblich(j) {
  if (!KM_JAHR) {
    KM_JAHR = {};
    const proJahr = {};
    AUTOS.forEach(a => { if (a.on && a.j && a.km) (proJahr[a.j] = proJahr[a.j] || []).push(a.km); });
    Object.keys(proJahr).forEach(j => { if (proJahr[j].length >= 5) KM_JAHR[j] = median(proJahr[j]); });
  }
  return KM_JAHR[j];
}

// Bewertet ein Auto: startet bei 50 Punkten, jeder Grund gibt Plus- oder Minuspunkte
function empfehlung(a) {
  const g = [];
  let p = 0;
  const grund = (pkt, text) => { p += pkt; g.push([pkt, text]); };
  if (a.ab != null) {
    const pk = Math.max(-30, Math.min(40, -a.ab * 1.5));
    grund(pk, a.ab <= -3
      ? `🟢 <b>Günstig</b>: ${a.vn} ähnliche Autos (gleiche Variante, Baujahr ±1, ähnliche km, gleicher Zustand) kosten fertig in Deutschland im Mittel ${zahl(a.mw)} €`
      : a.ab >= 3 ? `🔴 Teurer als ähnliche Autos (Marktwert ≈ ${zahl(a.mw)} €)`
      : `🟡 Fairer Preis (ähnliche Autos: ${zahl(a.mw)} €)`);
  } else if (a.pa === "?") grund(-5, `⚠️ Auffällig billig (ähnliche Autos ≈ ${zahl(a.mw)} €) – Anzahlung, Import ohne Zoll, Schaden oder Lockangebot? Genau prüfen`);
  else if (a.pa === "i") grund(-5, "🚢 Import-/Auktionsangebot – Preis meist ohne Transport, Zoll oder Reparatur");
  else if (!a.e) grund(-10, "❔ Kein Preis angegeben – erst beim Verkäufer anfragen");
  else g.push([0, "❔ Kein Marktvergleich möglich – zu wenige ähnliche Autos online"]);

  // Begehrte Werks-Ausstattung (seltene Extras zählen etwas mehr)
  // Bei der Z06 stecken diese Extras schon im 2LZ/3LZ-Paket – nicht doppelt zählen
  const imPaket = PROF === "c7z06" && a.zx && /[23]LZ/.test(a.zx.pk || "")
    ? ["Head-up-Display", "Sitzbelüftung", "Navigation", "Napa-Leder", "Performance Data Recorder"] : [];
  const gute = a.au.filter(n => (BEGEHRT[n] || [0])[0] > 0 && !imPaket.includes(n))
    .map(n => ({n, pkt: BEGEHRT[n][0] + (anteil(n) < 0.12 ? 1 : 0), text: BEGEHRT[n][1]}))
    .sort((x, y) => y.pkt - x.pkt);
  if (gute.length) {
    const summe = Math.min(24, gute.reduce((s, x) => s + x.pkt, 0));
    grund(summe, `✨ Begehrte Ausstattung: ${gute.map(x => `<b>${esc(x.n)}</b>${anteil(x.n) < 0.12 ? " (selten – nur " + Math.max(1, Math.round(anteil(x.n) * 100)) + " % der Angebote)" : ""}`).join(", ")}` +
      (a.ab != null && a.ab <= 0 ? " – und trotzdem nicht teurer als vergleichbare Autos" : ""));
  }
  a.au.filter(n => UMBAU_MINUS[n]).forEach(n => grund(UMBAU_MINUS[n][0], `🔩 ${UMBAU_MINUS[n][1]}`));
  // Getriebe: Handschalter sind deutlich gefragter
  if (PROF.startsWith("bmw") || /^s[467]/.test(PROF) && !/schalt/i.test(a.ge || "")) {}
  else if (/schalt/i.test(a.ge || "")) grund(PROF === "c7z06" ? 9 : 8, `🕹 Schaltgetriebe – bei ${/^s(197|550)$/.test(PROF) ? "Mustang" : PROF.startsWith("bmw") ? "BMW" : /^s[456]/.test(PROF) ? "Audi" : "Corvette"}-Fans deutlich gefragter als Automatik` +
    (anteil("_schalter") < 0.35 ? ` (nur ${Math.round(anteil("_schalter") * 100)} % der Angebote)` : ""));
  else if (/auto/i.test(a.ge || "")) grund(-2, "Automatik – weniger gefragt als Schaltgetriebe");
  // Modell-Besonderheiten
  if (/^s[45]/.test(PROF) && /facelift/i.test(a.va || "") && !/vorfacelift/i.test(a.va || "")) grund(4, "✨ Facelift (ab 2012) – überarbeitete Technik und Optik");
  if (PROF === "s5_8t" && /v8/i.test(a.va || "")) grund(5, "🔊 S5 mit 4.2-V8-Saugmotor – Kult-Sound");
  if (/^s[45]b9/.test(PROF) && /tdi/i.test(a.va || "")) grund(-3, "Diesel (TDI) – weniger emotional als der V6-Benziner");
  if (/^s[45]/.test(PROF) && /schalt/i.test(a.ge || "")) grund(3, "Handschalter – beim S4/S5 selten");
  if (PROF === "s6c7" && /avant/i.test(a.va || "")) grund(2, "S6 Avant – gefragter als die Limousine");
  if (PROF === "s6c7" && a.j >= 2015) grund(4, "✨ Facelift (ab 2015): 450 PS, Matrix-LED möglich");
  if (PROF === "s7c7" && a.j >= 2015) grund(4, "✨ Facelift (ab 2015): 450 PS, Matrix-LED möglich");
  if (PROF === "bmw5f" && /xdrive/i.test(a.va || "")) grund(2, "xDrive – Allrad, im Winter angenehm");
  if (PROF === "bmw5f" && /touring/i.test(a.va || "")) grund(2, "Touring (Kombi) – als 535i selten");
  if (PROF === "bmw5f" && a.c5 !== "sicher" && a.j === 2013) grund(-3, "EZ 2013: ob schon Facelift (ab 07/2013), im Inserat prüfen (LED-Rückleuchten, Blinker im Spiegel)");
  if (PROF === "bmw5g" && a.j >= 2020) grund(5, "✨ Facelift (LCI, ab 2020): neue Front/Leuchten, Mild-Hybrid, größerer Bildschirm");
  if (PROF === "bmw5g" && /touring/i.test(a.va || "")) grund(2, "Touring (Kombi)");
  if (PROF === "c6" && a.j >= 2008 && !/z06|zr1/i.test(a.va || "")) grund(5, "🔥 Ab 2008 mit LS3-Motor (437 PS) – deutlich gefragter als die LS2-Jahre 2005–2007");
  if (PROF === "c6" && /grand sport/i.test(a.va || "")) grund(4, "🏁 Grand Sport – breite Karosserie und Z06-Bremsen, sehr beliebt");
  if (PROF === "s197" && a.j >= 2013) grund(6, "✨ Facelift 2013–2014: neue Front, Xenon/LED-Leuchten, 420 PS – gefragter als 2011–2012");
  else if (PROF === "s197" && a.j && a.j <= 2012) grund(-2, "Vor-Facelift (2011–2012)");
  if (PROF === "s197" && /boss 302/i.test(a.va || "")) grund(10, "🏁 Boss 302 – limitiertes Sondermodell mit 444 PS, sehr wertstabil");
  if (PROF === "s197" && /gt500/i.test(a.va || "")) grund(5, "🐍 Shelby GT500 – Kompressor-V8, Topmodell");
  if (PROF === "s197" && /california special/i.test(a.va || "")) grund(3, "California Special – Sonderedition");
  if (PROF === "s550" && /gt500/i.test(a.va || "")) grund(8, "🐍 Shelby GT500 (760 PS) – Topmodell");
  if (PROF === "s550" && /gt350/i.test(a.va || "")) grund(7, "🏁 Shelby GT350 – Flatplane-V8 mit 8.250 U/min");
  if (PROF === "s550" && /bullitt|mach 1/i.test(a.va || "")) grund(5, "Bullitt / Mach 1 – limitierte Sondermodelle");
  if (PROF === "s550" && a.j >= 2018) grund(3, "✨ Facelift ab 2018: 450+ PS, Digitalcockpit, 10-Gang-Automatik");
  if (PROF === "bmw5d" && /M550d/.test(a.va || "")) grund(6, "🚀 M550d – Tri-Turbo mit 381 PS, selten");
  if (PROF === "bmw5d" && /535d/.test(a.va || "")) grund(3, "535d – Biturbo, deutlich mehr Leistung als der 530d");
  if (PROF === "bmw5d" && a.j >= 2014) grund(2, "Facelift (LCI) ab 07/2013");
  if (PROF === "s4b5" && /avant/i.test(a.va || "")) grund(3, "S4 B5 Avant – gesuchter als die Limousine");
  if (PROF === "c7z06" && a.zx && a.zx.pk === "3LZ") grund(6, "💎 3LZ – höchste Ausstattungslinie (Napa, Memory, PDR …)");
  else if (PROF === "c7z06" && a.zx && a.zx.pk === "2LZ") grund(3, "2LZ – gute Ausstattungslinie");

  if (a.z === "Gebraucht – Clean Title") grund(8, "✅ Clean Title – kein Unfall-/Salvage-Eintrag in den USA");
  else if (a.z === "Gebraucht") grund(4, "✅ Kein Unfall oder Schaden angegeben");
  else grund({"Unfall / Schaden": -15, "Defekt / Bastlerfahrzeug": -20}[a.z] || -10, `⚠️ Zustand: ${esc(a.z)}${a.zd ? " – " + esc(a.zd) : ""}`);
  if (a.ab != null && a.ab <= -25) grund(-5, "🕵️ Auffällig günstig – genau hinschauen (Papiere, versteckte Mängel, bei Vorkasse Betrugsgefahr)");
  if (a.um) grund(-5, `⚙️ Umbau / nicht original („${esc(a.um)}“)`);

  const mk = a.mk || {};
  if ((mk.pl || []).length) grund(Math.min(9, mk.pl.length * 3), `👍 Laut Inserat: ${mk.pl.map(x => esc(x[0])).join(", ")}`);
  if ((mk.re || []).length) grund(Math.min(6, Math.round(mk.re.length * 1.5)), `🔧 Schon erneuert/repariert: ${mk.re.map(x => esc(x[0])).join(", ")}`);
  if ((mk.ma || []).length) grund(-Math.min(16, mk.ma.length * 4), `⚠️ Mängel laut Inserat: ${mk.ma.map(x => esc(x[0])).join(", ")}`);

  const km0 = kmUeblich(a.j);
  if (a.km == null) grund(-3, "❔ Kilometerstand unbekannt");
  else if (km0 && a.km < km0 * 0.6) grund(6, `🛣 Wenig gelaufen: ${zahl(a.km)} km (üblich für ${a.j}: ca. ${zahl(km0)} km)`);
  else if (km0 && a.km > km0 * 1.5) grund(-6, `🛣 Viel gelaufen: ${zahl(a.km)} km (üblich für ${a.j}: ca. ${zahl(km0)} km)`);

  const nf = a.fz || (a.fo || []).length;
  if (nf >= 15) grund(4, `📷 ${nf} Fotos – gut zu beurteilen`);
  else if (nf <= 2) grund(-6, `📷 Nur ${nf} Foto${nf === 1 ? "" : "s"} – schwer zu beurteilen`);

  const pa = preisAenderung(a);
  if (pa && pa.diff < 0) grund(Math.min(8, 2 + Math.abs(pa.prozent)), `📉 Preis schon um ${-pa.prozent} % gesenkt (${datum(pa.seit)}) – der Verkäufer will verkaufen`);
  if (pa && pa.diff > 0) grund(-3, `📈 Preis wurde erhöht (+${pa.prozent} %)`);
  if (a.wd && a.wd.e && a.e && a.e < a.wd.e) grund(4, `🔁 Wurde neu eingestellt und ist jetzt ${zahl(a.wd.e - a.e)} € günstiger als vorher`);
  const seit = a.os || a.gef, tage = (Date.now() - new Date(seit)) / 864e5;
  if (tage > 60) grund(3, `⏳ Seit ${vorText(seit).replace("vor ", "")} online – Spielraum zum Verhandeln`);
  if (a.c5 !== "sicher") grund(-4, `❔ Nicht 100 % sicher, ob es ${/^(s197|bmw|s4|s5|s6|s7)/.test(PROF) ? "ein" : "eine"} ${KURZ} ist – im Inserat prüfen`);
  if (a.vc && a.vc.warnung) grund(-8, `⚠️ VIN-Prüfung: ${esc(a.vc.warnung)}`);
  herkunft(a).g.forEach(([pk, text]) => grund(pk, text));
  if (a.d != null && a.d < 300) grund(4, `📍 Nur ca. ${zahl(a.d)} km von dir – leicht anzuschauen`);

  g.sort((x, y) => Math.abs(y[0]) - Math.abs(x[0]));
  // 50 + Summe, weich auf 0–100 gebracht (so landen nicht alle guten Autos bei 100)
  const ec = echtheit(a);
  if (ec.stufe === "hoch") grund(-25, "⚠️ Echtheits-Check: " + ec.kurz);
  else if (ec.stufe === "info") grund(-3, "Dieselben Fotos/Texte auch bei einem anderen Verkäufer");
  return {punkte: Math.round(100 / (1 + Math.exp(-p / 28))), roh: p, gruende: g};
}

function empfStern(a) {
  const m = MERK[a.k];
  return `<button type="button" class="stern empf-stern${m ? " an" : ""}" data-merk-e="${esc(a.k)}" title="${m ? "Von der Merkliste nehmen" : "Merken"}">${m ? "★" : "☆"}</button>`;
}
// Stern in Empfehlungen / „wieder da“ / überall außerhalb der Hauptliste
document.addEventListener("click", e => {
  const s = e.target.closest && e.target.closest("[data-merk-e]");
  if (!s) return;
  e.stopPropagation(); e.preventDefault();
  const k = s.dataset.merkE, a = AUTOS.find(x => x.k === k);
  if (MERK[k]) delete MERK[k];
  else MERK[k] = {t: new Date().toISOString(), p: a ? a.e : null, n: ""};
  merkSichern();
  const an = !!MERK[k];
  document.querySelectorAll(`[data-merk-e="${CSS.escape(k)}"], .stern[data-merk="${CSS.escape(k)}"]`).forEach(b => {
    b.classList.toggle("an", an); b.textContent = an ? "★" : "☆"; b.title = an ? "Von der Merkliste nehmen" : "Merken";
  });
  meldung(an ? "⭐ Gemerkt – steht jetzt in der Merkliste" : "Von der Merkliste genommen");
}, true);
function empfKarte(r, platz) {
  const a = r.a, pk = r.punkte;
  const urteil = pk >= 80 ? "Top-Kandidat" : pk >= 68 ? "Sehr interessant" : pk >= 58 ? "Interessant" : "Solide";
  const farbe = pk >= 80 ? "#16a34a" : pk >= 68 ? "#65a30d" : pk >= 58 ? "#ca8a04" : "#9ca3af";
  return `<article class="empf-karte">${empfStern(a)}
    <button type="button" class="empf-bild" data-empf-detail="${esc(a.k)}">
      ${a.img ? `<img loading="lazy" src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : ""}
      <span class="empf-platz">#${platz}</span>${(a.fz || a.fo.length) > 1 ? `<span class="anzahl">📷 ${a.fz || a.fo.length}</span>` : ""}
    </button>
    <div class="empf-inhalt">
      <div class="empf-punkte"><div class="empf-balken"><i style="width:${pk}%;background:${farbe}"></i></div>
        <b style="color:${farbe}">${pk}</b><small>/100 · ${urteil}</small></div>
      <div class="preis">${a.p ? zahl(a.p) + " " + esc(a.w) : "Preis auf Anfrage"}${a.w !== "EUR" && a.e ? ` <small>≈ ${zahl(a.e)} €</small>` : ""}</div>
      ${a.dp && a.dp !== a.e ? `<div class="klein">fertig ${IN_CH ? "in der Schweiz" : "in Deutschland"} ≈ ${zahl(a.dp)} €${IN_CH ? ` (≈ ${zahl(chf(a.dp))} CHF)` : ""}</div>` : ""}
      <div class="titel">${esc(a.t)}</div>
      <div class="fakten">${[a.j, a.km != null ? zahl(a.km) + " km" : "", a.va, a.ge, a.fa && a.fa + (a.fq ? " (lt. Foto)" : ""), `${FLAGGE[a.la] || ""} ${esc(a.la)}`].filter(Boolean).map(x => `<span>${x}</span>`).join("")}</div>
      <div class="empf-warum">Warum?</div>
      <ul class="empf-gruende">${r.gruende.map(([p, text]) =>
        `<li class="${p > 0 ? "plus" : p < 0 ? "minus" : ""}"><span>${p > 0 ? "+" + Math.round(p) : p < 0 ? Math.round(p) : "±0"}</span><div>${text}</div></li>`).join("")}</ul>
      <div class="knoepfe2">
        <button type="button" class="k3" data-empf-detail="${esc(a.k)}">🔍 Fotos & Details</button>
        <a class="k3 k3-link" href="${esc(a.l)}" target="_blank" rel="noopener">Inserat öffnen</a>
        <button type="button" class="k3${VGL.includes(a.k) ? " an" : ""}" data-vgl="${esc(a.k)}">${VGL.includes(a.k) ? "✓ Im Vergleich" : "⚖ Vergleichen"}</button>
      </div>
    </div></article>`;
}

function wiederKarte(a) {
  const w = a.wd, gleich = w.w === a.w && w.p && a.p;
  const diff = gleich ? a.p - w.p : (a.e && w.e ? a.e - w.e : null), wae = gleich ? a.w : "€";
  const vorher = gleich ? w.p : w.e;
  return `<article class="empf-karte">${empfStern(a)}
    <button type="button" class="empf-bild" data-empf-detail="${esc(a.k)}">
      ${a.img ? `<img loading="lazy" src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : ""}
      ${diff ? `<span class="empf-platz" style="background:${diff < 0 ? "#16a34a" : "#dc2626"}">${diff < 0 ? "−" : "+"}${Math.abs(Math.round(diff / vorher * 100))} %</span>` : ""}
    </button>
    <div class="empf-inhalt">
      <div class="titel">${esc(a.t)}</div>
      <div class="fakten">${[a.j, a.km != null ? zahl(a.km) + " km" : "", a.fa && a.fa + (a.fq ? " (lt. Foto)" : ""), `${FLAGGE[a.la] || ""} ${esc(a.la)}${a.o ? " · " + esc(a.o) : ""}`].filter(Boolean).map(x => `<span>${x}</span>`).join("")}</div>
      <div class="wieder-zeitleiste">
        <div><small>VORHER</small><b>${w.p ? zahl(w.p) + " " + esc(w.w) : "?"}</b><span>${esc(w.q)} · ${datum(w.gef)} – ${datum(w.off)}${w.km != null ? " · " + zahl(w.km) + " km" : ""}</span>
          ${w.l ? `<a href="${esc(w.l)}" target="_blank" rel="noopener noreferrer">altes Inserat</a>` : ""}</div>
        <div class="pfeil">→</div>
        <div><small>JETZT</small><b>${a.p ? zahl(a.p) + " " + esc(a.w) : "?"}</b><span>${esc(a.q)} · seit ${datum(a.os || a.gef)}</span></div>
      </div>
      <p class="klein">${diff ? `${diff < 0 ? "📉 Jetzt <b>" + zahl(-diff) + " " + esc(wae) + " günstiger</b>" : "📈 Jetzt <b>" + zahl(diff) + " " + esc(wae) + " teurer</b>"} als beim letzten Mal. ` : "Gleicher Preis wie vorher. "}
        Erkannt an: ${w.s ? "gleicher Fahrgestellnummer (VIN) – sicher" : "gleichem Baujahr, km-Stand, Farbe und Ort/Verkäufer – vermutlich"}.</p>
      <div class="knoepfe2">
        <button type="button" class="k3" data-empf-detail="${esc(a.k)}">🔍 Fotos & Details</button>
        <a class="k3 k3-link" href="${esc(a.l)}" target="_blank" rel="noopener">Inserat öffnen</a>
      </div>
    </div></article>`;
}

function empfZeichnen() {
  const box = $("empf");
  if (!box) return;
  if (ANSICHT === "markt") { box.innerHTML = marktAnsicht(); return; }
  if (ANSICHT === "woche") { box.innerHTML = wochenAnsicht(); return; }
  if (ANSICHT === "wunsch") { box.innerHTML = wunschAnsicht(); wunschErgebnis(); return; }
  if (ANSICHT === "karte") { kartenAnsicht(box); return; }
  if (ANSICHT === "weg") {
    const gruppen = new Map();
    AUTOS.filter(a => AUSGEBLENDET[a.k]).forEach(a => { if (!gruppen.has(a.gr)) gruppen.set(a.gr, a); });
    const liste = [...gruppen.values()].sort((x, y) => String(AUSGEBLENDET[y.k].t || "").localeCompare(String(AUSGEBLENDET[x.k].t || "")));
    box.innerHTML = `<div class="empf-kopf"><h2>🚫 Ausgeblendet (${liste.length})</h2>
      <p>Diese Autos hast du mit ✕ aus allen Listen, Empfehlungen und Schnäppchen entfernt – auch wenn die Suche sie wieder findet.
      Mit „Wieder einblenden“ holst du eins zurück. Gespeichert ist das in diesem Browser (am Handy und PC also jeweils getrennt).</p>
      ${liste.length > 1 ? `<button type="button" class="k3" data-zurueck="alle" style="flex:none">↩ Alle wieder einblenden</button>` : ""}
      ${!liste.length ? `<p class="leer-hinweis">Noch nichts ausgeblendet. Tippe bei einem Auto auf das ✕ oben im Foto.</p>` : ""}${smartGelerntBox()}</div>` +
      liste.map(a => `<article class="empf-karte weg-karte">
        <button type="button" class="empf-bild" data-empf-detail="${esc(a.k)}">
          ${a.img ? `<img loading="lazy" src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : `<span class="weg-ohne">kein Foto</span>`}
        </button>
        <div class="empf-inhalt">
          <div class="preis">${a.p ? zahl(a.p) + " " + esc(a.w) : "Preis auf Anfrage"}</div>
          <div class="titel">${esc(a.t)}</div>
          <div class="fakten">${[a.j, a.km != null ? zahl(a.km) + " km" : "", `${FLAGGE[a.la] || ""} ${esc(a.la)}`, esc(a.q)].filter(Boolean).map(x => `<span>${x}</span>`).join("")}</div>
          <div class="klein">ausgeblendet am ${datum(AUSGEBLENDET[a.k].t)}${a.on ? "" : " · inzwischen offline"}</div>
          <div class="weg-gruende">Grund: ${WEG_GRUENDE.map(([g, n]) => `<button type="button" class="${AUSGEBLENDET[a.k].g === g ? "an" : ""}" data-weg-grund="${g}" data-k="${esc(a.k)}">${n}</button>`).join("")}</div>
          <div class="knoepfe2">
            <button type="button" class="k3" data-zurueck="${esc(a.k)}">↩ Wieder einblenden</button>
            <a class="k3 k3-link" href="${esc(a.l)}" target="_blank" rel="noopener">Inserat öffnen</a>
          </div>
        </div></article>`).join("");
    return;
  }
  if (ANSICHT === "wieder") {
    const neu = AUTOS.filter(a => a.wd && a.on).sort((x, y) => (y.gef || "").localeCompare(x.gef || ""));
    const pause = AUTOS.filter(a => a.ub && a.ub.length && a.on && !a.wd);
    box.innerHTML = `<div class="empf-kopf"><h2>🔁 Wieder eingestellt</h2>
      <p>Hier landen Autos, die <b>offline gingen und später wieder auftauchten</b> – als neues Inserat (gleiche Fahrgestellnummer,
      oder gleiches Baujahr + km-Stand + Farbe + Ort/Verkäufer) oder dasselbe Inserat nach einer Pause. Oft hat der Verkäufer dabei den Preis geändert –
      ein Zeichen, wie dringend er verkaufen will.</p>
      ${!neu.length && !pause.length ? `<p class="leer-hinweis">Bisher ist noch kein Auto wieder aufgetaucht. Die Suche achtet ab jetzt bei jedem Lauf darauf –
        je länger sie läuft, desto mehr findet sie hier.</p>` : ""}</div>` +
      neu.map(wiederKarte).join("") +
      (pause.length ? `<h3 class="empf-zwischen">⏸ Waren kurz offline und sind wieder da (${pause.length})</h3>` +
        pause.map(a => { const r = empfehlung(a); return empfKarte({a, ...r}, "⏸").replace("#⏸", "⏸"); }).join("") : "");
    return;
  }
  const kand = (EMPF_MIT_FILTER ? (GEFILTERT || []) : AUTOS).filter(a => a.on && !AUSGEBLENDET[a.k] && (!NUR_MIT_FOTOS() || hatFotos(a)) && a.ak !== "Auktion" && a.z !== "Totalschaden / Salvage" && a.e);
  const best = new Map();
  kand.forEach(a => {
    const r = {a, ...empfehlung(a)}, alt = best.get(a.gr);
    if (!alt || r.roh > alt.roh) best.set(a.gr, r);
  });
  const top = [...best.values()].sort((x, y) => y.roh - x.roh || (x.a.dp || x.a.e) - (y.a.dp || y.a.e)).slice(0, 25);
  const W = ausstWert();
  box.innerHTML = `<div class="empf-kopf"><h2>🏆 Meine Empfehlungen</h2>
    <p>Ich habe <b>${zahl(best.size)} Autos</b> bewertet (${EMPF_MIT_FILTER ? "nur die, die zu deinen Filtern passen" : "alle, die gerade online sind"} – ohne Auktionen und Totalschäden).
    Jedes Auto startet bei 50 Punkten und bekommt Plus- oder Minuspunkte für: <b>Preis im Vergleich zum Markt</b> (zählt am meisten),
    <b>begehrte Werks-Ausstattung</b> (z. B. ${PROF === "c7z06" ? "Z07, Competition-Sitze, 3LZ" : PROF === "s197" ? "Recaro, Brembo/Track-Paket, Boss 302" : PROF.startsWith("bmw") ? "M Sportpaket, Head-up, Bowers & Wilkins, Standheizung" : /^s[456]/.test(PROF) ? "Sportdifferenzial, Schalensitze, B&O, Keramikbremse" : "Z51, HUD, Sportsitze"}) und <b>Schaltgetriebe</b>,
    <b>Herkunft</b> (Schnee-/Salzregion = Rostgefahr, Sonnenstaat und Nähe zum Hafen = Plus), Zustand, Kilometer, was im Inseratstext steht (Mängel, erneuerte Teile, Pluspunkte), Anzahl Fotos,
    Preissenkungen und wie lange es schon online ist. Unter jedem Auto steht genau, <b>warum</b>.</p>
    <p class="klein">Das ist eine Rechenhilfe, keine Garantie – Zustand, Papiere und Historie immer selbst prüfen bzw. prüfen lassen.</p>
    <label class="empf-schalter"><input type="checkbox" id="empf-filter"${EMPF_MIT_FILTER ? " checked" : ""}> Nur Autos, die zu meinen Filtern oben passen</label>
    ${W.length ? `<details class="empf-ausst"><summary>📊 Welche Ausstattung ist gefragt? (${W.length} Ausstattungen)</summary>
      <p class="klein"><b>Begehrtheit</b> = wie gefragt die Ausstattung bei Käufern ist (Kennerwissen: Foren, Händler, Auktionen) – das zählt für die Punkte.
      <b>Aufpreis</b> = wie viel teurer Autos damit gerade angeboten werden als vergleichbare ohne (aus den aktuellen Angeboten; schwankt, solange es wenige Autos sind).
      Nachgerüstete Umbauten zählen nicht als Plus.</p>
      <table><tr><th></th><th>Begehrtheit</th><th>Aufpreis</th><th>Wie häufig</th></tr>${[...W].sort((x, y) => ((BEGEHRT[y.n] || [0])[0]) - ((BEGEHRT[x.n] || [0])[0])).map(x => {
        const b = (BEGEHRT[x.n] || [0])[0];
        return `<tr><td>${esc(x.n)}</td><td>${b > 0 ? "★".repeat(Math.min(5, Math.ceil(b / 2))) : b < 0 ? "<span class='rot'>Umbau</span>" : "–"}</td>
        <td class="${x.wert > 0 ? "gruen" : x.wert < 0 ? "rot" : ""}">${x.wert > 0 ? "+" : ""}${x.wert} %</td>
        <td class="klein">${Math.max(1, Math.round(anteil(x.n) * 100))} % der Autos${x.gesenkt ? ` · ${x.gesenkt}× Preis gesenkt` : ""}</td></tr>`; }).join("")}
        <tr><td>Schaltgetriebe</td><td>${"★".repeat(PROF === "c7z06" ? 5 : 4)}</td><td></td><td class="klein">${Math.round(anteil("_schalter") * 100)} % der Autos</td></tr></table></details>` : ""}
    </div>` + (top.length ? top.map((r, i) => empfKarte(r, i + 1)).join("") : `<p class="leer-hinweis">Keine Autos passen zu diesen Filtern.</p>`);
}

function ansichtSetzen(v) {
  ANSICHT = v;
  try { localStorage.setItem("ansicht-" + PROF, v); } catch (e) {}
  document.querySelectorAll("[data-ansicht]").forEach(b => b.classList.toggle("an", b.dataset.ansicht === v));
  const mehr = document.getElementById("mehr-ansicht");
  if (mehr) { mehr.open = false; mehr.classList.toggle("an", ["woche", "markt", "karte", "weg"].includes(v)); }
  const liste = v === "liste" || v === "merk";
  const mb = document.getElementById("merk-box");
  if (mb && mb.style) mb.style.display = v === "merk" ? "flex" : "none";
  if (liste && ansichtSetzen.vorher !== undefined && (ansichtSetzen.vorher === "merk") !== (v === "merk")) zeigen();
  ansichtSetzen.vorher = v;
  [$("liste"), $("info"), document.getElementById("besuch-box"), document.querySelector(".top-box"), document.getElementById("zuletzt")]
    .forEach(x => { if (x && x.style) x.style.display = liste ? "" : "none"; });
  const box = $("empf");
  if (box && box.style) box.style.display = liste ? "none" : "";
  if (!liste) empfZeichnen();
}
// ================= 🤖 Smart: lernt, warum du Autos ausblendest =================
// Beim ✕ fragt die Seite kurz nach dem Grund. Aus "anderes Modell", "falsche Angaben" und
// "kein ganzes Auto" lernt sie (Wörter im Titel, Verkäufer, fehlende Angaben …) und markiert
// ähnliche Autos. Alles bleibt in diesem Browser gespeichert.
const WEG_GRUENDE = [["modell", "🚗 Anderes Modell"], ["angaben", "✏️ Falsche Angaben"], ["kein", "🧩 Kein ganzes Auto / Teile / Fake"],
  ["zustand", "💥 Zustand / Unfall"], ["preis", "💶 Zu teuer"], ["mag", "👎 Gefällt mir nicht"]];
const WEG_GRUND_NAME = Object.fromEntries(WEG_GRUENDE);
const LERN_GRUENDE = new Set(["modell", "angaben", "kein"]);
const SMART_STOP = new Set(["chevrolet", "chevy", "corvette", "ford", "mustang", "bmw", "5er", "535i", "540i", "xdrive", "touring", "limousine", "audi", "avant", "quattro", "tfsi", "sportback", "the", "and", "for", "mit", "und", "der", "die", "das",
  "coupe", "coupé", "convertible", "cabrio", "auto", "car", "sale", "verkauf", "verkaufe", "zum", "von", "with"]);
// Vorwissen (gilt sofort, auch ohne Lernen): typische Nicht-Autos
const SMART_VORWISSEN = [
  [/\b(replica|nachbau|kit\s*car|bausatz|modellauto|diecast|spielzeug|1:(?:8|12|18|24|43))\b/i, "kein", "Nachbau / Modellauto"],
  [/\b(ersatzteile?|teileträger|parts\s*car|schlachtfest|ausschlachten|motor\s*only|engine\s*only|rolling\s*chassis|body\s*only|felgensatz|wheels?\s*only|hardtop\s*only|nur\s*(?:motor|felgen|karosserie|getriebe))\b/i, "kein", "Teile statt ganzes Auto"],
];
let SMART = {};   // k -> {grund, warum}
function smartMerkmale(a) {
  const woerter = new Set(`${a.t || ""} ${a.va || ""}`.toLowerCase().replace(/[^a-z0-9äöüß.+]+/g, " ").split(" ")
    .filter(x => x.length >= 3 && !/^\d+$/.test(x) && !SMART_STOP.has(x)));
  const m = [...woerter].map(x => "w:" + x);
  if (a.v) m.push("v:" + String(a.v).toLowerCase().trim());
  if (a.c5 !== "sicher") m.push("f:unsicher");
  if (!hatFotos(a)) m.push("f:ohne Fotos");
  if (a.km == null) m.push("f:ohne km");
  if (!a.j) m.push("f:ohne Baujahr");
  if (a.p != null && a.p < 3000) m.push("f:sehr billig");
  return m;
}
function smartMerkmalText(f) {
  return f.startsWith("w:") ? `„${f.slice(2)}“ im Titel` : f.startsWith("v:") ? `Verkäufer „${f.slice(2)}“` : f.slice(2);
}
function smartLernen() {
  SMART = {};
  const pos = {}, neg = {}, grundVon = {};
  let nP = 0, nN = 0;
  const gesehen = new Set();
  for (const a of AUTOS) {
    if (gesehen.has(a.gr)) continue;   // dasselbe Auto auf mehreren Seiten nur einmal zählen
    gesehen.add(a.gr);
    const w = AUSGEBLENDET[a.k];
    const ms = smartMerkmale(a);
    if (w && LERN_GRUENDE.has(w.g)) {
      nP++;
      ms.forEach(f => { pos[f] = (pos[f] || 0) + 1; (grundVon[f] ||= {})[w.g] = ((grundVon[f] || {})[w.g] || 0) + 1; });
    } else if (!w) {
      nN++;
      ms.forEach(f => { neg[f] = (neg[f] || 0) + 1; });
    }
  }
  for (const a of AUTOS) {
    if (AUSGEBLENDET[a.k]) continue;
    // 1. Vorwissen
    const vw = SMART_VORWISSEN.find(([re]) => re.test(a.t || ""));
    if (vw && (a.km == null || vw[1] === "kein")) { SMART[a.k] = {grund: vw[1], warum: [vw[2]]}; continue; }
    // 2. Gelerntes (erst ab 3 ausgeblendeten Autos mit Grund)
    if (nP < 3) continue;
    let punkte = 0; const belege = [];
    for (const f of smartMerkmale(a)) {
      const cP = pos[f] || 0;
      if (cP < 2) continue;   // ein Merkmal muss mindestens 2× bei ausgeblendeten Autos vorkommen
      const g = Math.log((cP + 0.5) / (nP + 1)) - Math.log(((neg[f] || 0) + 0.5) / (nN + 1));
      if (g > 0.7) { punkte += g; belege.push([g, f]); }
    }
    if (punkte >= 3.2 && belege.length) {
      belege.sort((x, y) => y[0] - x[0]);
      const haupt = belege[0][1];
      const gz = grundVon[haupt] || {};
      const grund = Object.keys(gz).sort((x, y) => gz[y] - gz[x])[0] || "modell";
      SMART[a.k] = {grund, warum: belege.slice(0, 3).map(([, f]) => `${smartMerkmalText(f)} (${pos[f]}× ausgeblendet)`)};
    }
  }
}
function smartHinweis(a) {
  const s = SMART[a.k];
  if (!s) return "";
  return `<span class="smart-hinweis" title="Ähnlich wie Autos, die du ausgeblendet hast: ${esc(s.warum.join(" · "))}">🤖 vermutlich unpassend: ${esc((WEG_GRUND_NAME[s.grund] || "").replace(/^\S+\s/, ""))}</span>`;
}
function SMART_MODUS() { const f = document.getElementById("f-smart"); return f ? f.value : ""; }
function smartGrundFragen(k) {
  document.getElementById("weg-grund")?.remove();
  document.body.insertAdjacentHTML("beforeend", `<div class="weg-grund" id="weg-grund" data-k="${esc(k)}">
    <b>Warum ausgeblendet?</b> <small>Die Seite lernt daraus und markiert ähnliche Autos.</small>
    <div>${WEG_GRUENDE.map(([g, n]) => `<button type="button" data-weg-grund="${g}">${n}</button>`).join("")}
    <button type="button" data-weg-grund="" class="leise">Überspringen</button></div></div>`);
  clearTimeout(smartGrundFragen.t);
  smartGrundFragen.t = setTimeout(() => document.getElementById("weg-grund")?.remove(), 15000);
}
function smartGelerntBox() {
  const gruende = {};
  Object.values(AUSGEBLENDET).forEach(w => { if (w.g) gruende[w.g] = (gruende[w.g] || 0) + 1; });
  const markiert = AUTOS.filter(a => SMART[a.k] && a.on).length;
  const liste = Object.entries(gruende).map(([g, n]) => `${WEG_GRUND_NAME[g] || g}: ${n}`).join(" · ");
  return `<div class="smart-box"><b>🤖 Was die Seite gelernt hat</b><br>
    ${liste ? `Gründe bisher: ${liste}<br>` : "Noch keine Gründe angegeben – beim nächsten ✕ einfach den Grund antippen.<br>"}
    ${markiert ? `Gerade <b>${markiert}</b> Autos als „vermutlich unpassend“ markiert (🤖 auf der Karte, Erklärung beim Antippen).` : "Gerade nichts markiert."}
    <br><small>Lernt erst ab 3 ausgeblendeten Autos mit Grund „Anderes Modell“, „Falsche Angaben“ oder „Kein ganzes Auto“.
    Unter „➕ Weitere Filter → 🤖 Smart-Filter“ kannst du markierte Autos auch ganz ausblenden.</small></div>`;
}

function wegZahl() {
  const n = new Set(AUTOS.filter(a => AUSGEBLENDET[a.k]).map(a => a.gr)).size;
  const z = $("weg-zahl");
  if (z) z.textContent = n ? `(${n})` : "";
}
document.addEventListener("click", e => {
  const w = e.target.closest("[data-weg]");
  if (w) {
    e.stopPropagation();
    const a = AUTOS.find(x => x.k === w.dataset.weg);
    if (!a) return;
    // dasselbe Auto auf anderen Seiten gleich mit ausblenden
    const zeit = new Date().toISOString();
    AUTOS.filter(x => x.gr === a.gr).forEach(x => { AUSGEBLENDET[x.k] = {t: zeit}; });
    VGL = VGL.filter(k => !AUSGEBLENDET[k]); vglSichern();
    ausgeblendetSichern(); wegZahl();
    smartGrundFragen(a.k);
    if (document.getElementById("detail") && w.closest("#d-info") && typeof detailZu === "function") detailZu();
    const karte = document.querySelector(`#liste article[data-gr="${a.gr}"]`);
    if (karte) karte.remove();
    if (ANSICHT && ANSICHT !== "liste") empfZeichnen();
    document.querySelectorAll(`.top-karte[data-top="${CSS.escape(a.k)}"]`).forEach(x => x.remove());
    return;
  }
  const wg = e.target.closest("[data-weg-grund]");
  if (wg) {
    const box = document.getElementById("weg-grund");
    const k = wg.dataset.k || (box && box.dataset.k);
    const a = AUTOS.find(x => x.k === k);
    if (a && wg.dataset.wegGrund) AUTOS.filter(x => x.gr === a.gr).forEach(x => { if (AUSGEBLENDET[x.k]) AUSGEBLENDET[x.k].g = wg.dataset.wegGrund; });
    ausgeblendetSichern();
    if (box) box.remove();
    const vorher = Object.keys(SMART).length;
    smartLernen();
    const neu = Object.keys(SMART).length - vorher;
    if (ANSICHT === "weg") empfZeichnen(); else zeigen();
    meldung(wg.dataset.wegGrund && LERN_GRUENDE.has(wg.dataset.wegGrund) && neu > 0 ? `🤖 Gelernt – ${neu} ähnliche Autos markiert` : "🚫 Ausgeblendet – zurückholen im Reiter „Ausgeblendet“");
    return;
  }
  const z = e.target.closest("[data-zurueck]");
  if (z) {
    if (z.dataset.zurueck === "alle") AUSGEBLENDET = {};
    else { const a = AUTOS.find(x => x.k === z.dataset.zurueck); AUTOS.filter(x => !a || x.gr === a.gr).forEach(x => delete AUSGEBLENDET[x.k]); delete AUSGEBLENDET[z.dataset.zurueck]; }
    ausgeblendetSichern(); wegZahl(); smartLernen(); zeigen(); empfZeichnen();
    meldung("↩ Wieder eingeblendet");
    return;
  }
  const b = e.target.closest("[data-ansicht]");
  if (b) { ansichtSetzen(b.dataset.ansicht); return; }
  const d = e.target.closest("[data-empf-detail]");
  if (d) { const a = AUTOS.find(x => x.k === d.dataset.empfDetail); if (a) detailOeffnen(a); }
});
(() => {
  const n = AUTOS.filter(a => a.on && (a.wd || (a.ub && a.ub.length))).length;
  if (n && $("wieder-zahl")) $("wieder-zahl").textContent = `(${n})`;
})();
wegZahl();
merkZahl();
ansichtSetzen(ANSICHT);
// Alle Fotos und ganze Texte nachladen (Cloud: daten_<id>_x.js), ohne das erste Zeichnen aufzuhalten
if (__CLOUD__ && typeof document !== "undefined" && document.createElement) {
  window.AUTOEXTRA = x => {
    for (const a of AUTOS) { const e = x[a.k]; if (e) { a.fo = e[0].length ? e[0] : a.fo; a.b = e[1]; if (e[2]) a.bu = e[2]; } }
    if ((window.scrollY || 0) < 300 && ANSICHT === "liste") zeigen();
  };
  const s = document.createElement("script");
  s.src = "daten_" + PROF + "_x.js?v=__DATEN_VERSION__"; s.async = true;
  setTimeout(() => document.body.appendChild(s), 50);
}
(() => {
  const m = document.getElementById("mehr-ansicht");
  if (!m) return;
  // Menü aus der wischbaren Leiste holen: sonst schneidet die Leiste es am Handy (v. a. iPhone) ab
  const menue = m.querySelector(".mehr-menue");
  document.body.appendChild(menue);
  menue.hidden = true;
  m.addEventListener("toggle", () => {
    menue.hidden = !m.open;
    if (!m.open) return;
    const r = m.querySelector("summary").getBoundingClientRect();
    menue.style.top = Math.round(r.bottom + 4) + "px";
    menue.style.right = Math.max(8, Math.round(innerWidth - Math.min(r.right, innerWidth))) + "px";
  });
  menue.addEventListener("click", e => { if (e.target.closest("button, a")) setTimeout(() => { m.open = false; }, 0); });
  document.addEventListener("click", e => { if (m.open && !m.contains(e.target) && !menue.contains(e.target)) m.open = false; });
  addEventListener("scroll", () => { if (m.open) m.open = false; }, {passive: true});
  addEventListener("scroll", () => { if (m.open) m.open = false; }, {passive: true});
})();

// ================= Import-Fahrplan =================
function importFahrplan(a) {
  const usa = ["USA", "Kanada"].includes(a.la), japan = ["Japan", "Australien", "Neuseeland"].includes(a.la);
  const teil = re => (a.imp.teile.find(x => re.test(x[0])) || [0, 0])[1];
  const eur = v => v ? ` <b>≈ ${zahl(v)} €</b>` : "";
  const staat = a.la === "USA" ? usStaat(a.o) : "";
  const hafennah = staat && US_HAFEN.has(staat), weit = staat && US_WEIT.has(staat);
  const schritte = [];
  const s = (symbol, titel, dauer, text, kosten) => schritte.push(`<li><span class="fp-sym">${symbol}</span><div><b>${titel}</b> <small>${dauer}</small>${kosten || ""}<br><span class="klein">${text}</span></div></li>`);
  if (IMPORT_OPT.historie.an && usa) s("📄", "Historie prüfen", "sofort", "Carfax/AutoCheck mit der VIN abrufen: Unfälle, Besitzer, km-Stand, Title-Status.", eur(teil(/historie/i)));
  if (IMPORT_OPT.check.an) s("🔍", "Fahrzeugcheck vor Ort", "2–5 Tage", "Ein unabhängiger Prüfer schaut sich das Auto an (Rost, Unfallspuren, Technik, Probefahrt) und schickt Fotos und Bericht.", eur(teil(/fahrzeugcheck/i)));
  s("💳", "Kauf & Bezahlung", "1–7 Tage",
    IMPORT_OPT.treuhand.an ? "Bezahlung über Treuhand (Escrow): Das Geld wird erst freigegeben, wenn Auto und Papiere da sind." : "Kaufvertrag (Bill of Sale) und Überweisung. Tipp: Bei hohen Beträgen Treuhand nutzen.",
    eur(a.e) + (IMPORT_OPT.treuhand.an ? ` + Treuhand${eur(teil(/treuhand/i))}` : "") + (teil(/auktions|makler/i) ? ` + Gebühr${eur(teil(/auktions|makler/i))}` : ""));
  if (usa) s("📑", "Papiere", "1–3 Wochen", "Original-Title (Eigentumsnachweis) muss vor der Verschiffung beim Spediteur sein – ohne Title kein Export.", "");
  s("🚛", "Transport zum Hafen", hafennah ? "2–5 Tage" : weit ? "1–2 Wochen" : "3–10 Tage",
    usa ? (hafennah ? `${staat} liegt nah an einem Ostküsten-/Golfhafen.` : weit ? `${staat} liegt weit von den Häfen – längerer Landtransport.` : "Abholung und Fahrt zum nächsten Verschiffungshafen.")
        : japan ? "Der Exporthändler bringt das Auto zum Hafen und erledigt die Exportpapiere." : "Abholung beim Verkäufer.", "");
  s("🚢", "Verschiffung", usa ? "3–6 Wochen" : japan ? "6–8 Wochen" : "1–2 Wochen",
    `${usa || japan ? "RoRo-Schiff oder Container" : "Autotransporter"} nach ${IN_CH ? "Bremerhaven/Antwerpen, dann per LKW in die Schweiz" : "Bremerhaven"}.` +
    (IMPORT_OPT.versicherung.an ? " Mit Transportversicherung." : " Tipp: Transportversicherung abschließen."),
    eur(teil(/^transport$/i) || teil(/transport bis/i)) + (IMPORT_OPT.versicherung.an ? ` + Versicherung${eur(teil(/versicherung/i))}` : ""));
  s("🛃", "Verzollung", "1–5 Tage", IN_CH ? "Zoll nach Gewicht, 4 % Automobilsteuer und 8,1 % MWST." :
    (a.imp.oldtimer ? "Über 30 Jahre: 0 % Zoll und 7 % Einfuhrumsatzsteuer (nur im Originalzustand)." : "10 % Zoll und 19 % Einfuhrumsatzsteuer auf Kaufpreis plus Transport."),
    eur(teil(/zoll/i) + teil(/einfuhr|mwst|automobilsteuer/i)));
  if (IMPORT_OPT.lieferung.an) s("🏠", "Lieferung zu dir", "2–5 Tage", "Spedition vom Hafen bis vor die Tür.", eur(teil(/lieferung/i)));
  if (IMPORT_OPT.umbau.an) s("🔧", "Umbau & Abnahme", "2–6 Wochen", IN_CH ? "Abgas- und Lärmgutachten, ggf. Umbauten, MFK-Prüfung." :
    "Umrüstung auf EU-Vorschriften (z. B. gelbe Blinker, Nebelschlussleuchte, Licht) und TÜV-Vollabnahme nach §21.", eur(teil(/umbau|gutachten|abnahme|mfk|prüfung/i)));
  else s("⚠️", "Umbau abgewählt", "", "Ohne Umrüstung und Abnahme bekommt das Auto in " + (IN_CH ? "der Schweiz" : "Deutschland") + " keine Zulassung.", "");
  s("🪪", "Zulassung", "1–3 Tage", "Versicherung abschließen, Kennzeichen holen – fertig.", "");
  const wochen = usa ? (IMPORT_OPT.umbau.an ? "8–14" : "6–10") : japan ? (IMPORT_OPT.umbau.an ? "10–16" : "8–12") : "3–6";
  return `<details class="fahrplan"><summary>🗓 Import-Fahrplan: ca. <b>${wochen} Wochen</b> bis zur Zulassung</summary><ol>${schritte.join("")}</ol>
    <p class="klein">Zeiten und Kosten sind Erfahrungswerte und Schätzungen.</p></details>`;
}
function importDialog() {
  let p = document.getElementById("imp-popup");
  if (!p) {
    document.body.insertAdjacentHTML("beforeend", `<div class="vgl-popup" id="imp-popup"><div class="vgl-fenster imp-fenster">
      <button type="button" class="hp-zu vgl-zu" aria-label="Schließen">✕</button><h3>⚙️ Was brauchst du beim Import?</h3>
      <div id="imp-liste"></div>
      <div class="knoepfe2"><button type="button" class="k3" data-imp-std="1">Standard</button><button type="button" class="k1 imp-fertig">Fertig – neu rechnen</button></div></div></div>`);
    p = document.getElementById("imp-popup");
    p.addEventListener("click", e => {
      if (e.target === p || e.target.closest(".vgl-zu") || e.target.closest(".imp-fertig")) {
        p.querySelectorAll("[data-opt]").forEach(x => { const o = IMPORT_OPT[x.dataset.opt]; if (x.type === "checkbox") o.an = x.checked; else if (x.value !== "") o.wert = +x.value; });
        try { localStorage.setItem("import-optionen", JSON.stringify(IMPORT_OPT)); } catch (x) {}
        p.hidden = true; document.body.style.overflow = "";
        importAnpassen(); zeigen();
        meldung("Preise „fertig " + ZIEL + "“ neu berechnet");
        return;
      }
      if (e.target.closest("[data-imp-std]")) { IMPORT_OPT = JSON.parse(JSON.stringify(IMPORT_OPT_STD)); importDialog(); }
    });
  }
  document.getElementById("imp-liste").innerHTML = Object.entries(IMPORT_OPT).map(([k, o]) => `<label class="imp-zeile">
      <input type="checkbox" data-opt="${k}"${o.an ? " checked" : ""}>
      <div><b>${o.name}</b><br><span class="klein">${o.hilfe}</span></div>
      ${k === "umbau" ? "" : `<span class="imp-wert"><input type="number" inputmode="decimal" step="any" min="0" data-opt="${k}" value="${o.wert}"> ${o.pro ? "%" : "€"}</span>`}
    </label>`).join("");
  p.hidden = false; document.body.style.overflow = "hidden";
}
document.addEventListener("click", e => { if (e.target.closest("[data-impopt]")) { e.preventDefault(); e.stopPropagation(); importDialog(); } });

// ================= Diagramme =================
function linienDiagramm(reihen, hoehe = 220) {
  const alle = reihen.flatMap(r => r.punkte.filter(p => p[1] != null));
  if (alle.length < 2) return "";
  const daten = [...new Set(alle.map(p => p[0]))].sort();
  const werte = alle.map(p => p[1]);
  let min = Math.min(...werte), max = Math.max(...werte);
  if (max === min) { max += 1000; min -= 1000; }
  const pad = (max - min) * 0.1; min -= pad; max += pad;
  const B = 600, L = 70, R = 10, O = 12, U = 28, H = hoehe;
  const x = d => L + (daten.length === 1 ? 0 : daten.indexOf(d) / (daten.length - 1) * (B - L - R));
  const y = v => O + (1 - (v - min) / (max - min)) * (H - O - U);
  const yTicks = [0, 0.5, 1].map(f => min + f * (max - min));
  const xTicks = [daten[0], daten[Math.floor((daten.length - 1) / 2)], daten[daten.length - 1]];
  return `<svg class="diagramm" viewBox="0 0 ${B} ${H}" role="img">
    ${yTicks.map(v => `<line x1="${L}" x2="${B - R}" y1="${y(v)}" y2="${y(v)}" class="raster"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${zahl(Math.round(v / 100) * 100)} €</text>`).join("")}
    ${[...new Set(xTicks)].map(d => `<text x="${x(d)}" y="${H - 8}" text-anchor="middle">${datum(d).slice(0, -5)}</text>`).join("")}
    ${reihen.map(r => { const pk = r.punkte.filter(p => p[1] != null);
      return `<polyline fill="none" stroke="${r.farbe}" stroke-width="2.5" points="${pk.map(p => `${x(p[0])},${y(p[1])}`).join(" ")}"/>` +
        pk.map(p => `<circle cx="${x(p[0])}" cy="${y(p[1])}" r="3" fill="${r.farbe}"><title>${datum(p[0])}: ${zahl(p[1])} €</title></circle>`).join(""); }).join("")}
  </svg><div class="legende">${reihen.map(r => `<span><i style="background:${r.farbe}"></i>${r.name}</span>`).join("")}</div>`;
}
function preisKurve(a) {
  const pv = (a.pv || []).filter(x => x.preis != null);
  if (pv.length < 2) return "";
  const pk = pv.map(x => [x.datum, x.preis]);
  pk.push([new Date().toISOString().slice(0, 10), pv[pv.length - 1].preis]);
  return `<div class="preis-kurve"><b>📈 Preisverlauf (${esc(a.w)})</b>${linienDiagramm([{name: a.w, farbe: "#2563eb", punkte: pk}], 150).replace(/ €</g, "<")}</div>`;
}

// ================= Markt-Reiter: Verlauf, Baujahre, vermutlich verkauft =================
function marktAnsicht() {
  const tage = (MARKT.tage || []);
  const kurve = linienDiagramm([
    {name: `Europa (fertig ${ZIEL_KURZ === "CH" ? "in DE gerechnet" : "in DE"})`, farbe: "#2563eb", punkte: tage.map(d => [d.datum, d.eu])},
    {name: "USA/Kanada inkl. Import", farbe: "#dc2626", punkte: tage.map(d => [d.datum, d.us])},
  ]);
  const erst = tage.find(d => d.eu || d.us), letzt = [...tage].reverse().find(d => d.eu || d.us);
  const trend = (f) => erst && letzt && erst[f] && letzt[f] && erst !== letzt ? Math.round((letzt[f] - erst[f]) / erst[f] * 100) : null;
  const tEu = trend("eu"), tUs = trend("us");
  const trendText = (t, name) => t == null ? "" : `<span class="${t < 0 ? "gruen" : t > 0 ? "rot" : ""}">${name}: ${t > 0 ? "📈 +" : t < 0 ? "📉 " : "± "}${t} %</span>`;
  const maxJ = Math.max(1, ...MARKT.jahre.flatMap(j => [j.eu || 0, j.us || 0]));
  const balken = MARKT.jahre.filter(j => j.eu || j.us).map(j => `<div class="bj-zeile"><b>${j.j}</b><div class="bj-balken">
      ${j.eu ? `<div style="width:${j.eu / maxJ * 100}%;background:#2563eb"><span>${zahl(j.eu)} € <small>(${j.eun})</small></span></div>` : ""}
      ${j.us ? `<div style="width:${j.us / maxJ * 100}%;background:#dc2626"><span>${zahl(j.us)} € <small>(${j.usn})</small></span></div>` : ""}</div></div>`).join("");
  return `<div class="empf-kopf"><h2>📈 Markt</h2>
    <h3>Preisentwicklung</h3>
    ${kurve ? `<p>Mittlerer Preis (Median) aller Angebote ohne Schaden und ohne Auktionen, Tag für Tag. ${trendText(tEu, "Europa")} ${trendText(tUs, "USA")}
      ${erst && letzt ? `<span class="klein">(${datum(erst.datum)} → ${datum(letzt.datum)})</span>` : ""}</p>${kurve}` :
      `<p class="leer-hinweis">Die Kurve erscheint, sobald ein paar Tage Daten gesammelt sind.</p>`}
    <p class="klein">Die Suche schreibt erst seit Anfang Dezember mit – je länger sie läuft, desto aussagekräftiger wird die Kurve.</p>
    <h3>Preis nach Baujahr</h3>
    <div class="legende"><span><i style="background:#2563eb"></i>Europa</span><span><i style="background:#dc2626"></i>USA/Kanada fertig in DE</span><span class="klein">(Anzahl Angebote)</span></div>
    ${balken}
  </div><div class="empf-kopf"><details class="markt" open>${$("markt").innerHTML}</details></div>${verkauftAnsicht()}`;
}
function verkauftAnsicht() {
  const weg = AUTOS.filter(a => !a.on && a.off && !a.wn && !AUSGEBLENDET[a.k]).sort((x, y) => (y.off || "").localeCompare(x.off || ""));
  const tageOnline = a => Math.max(0, Math.round((new Date(a.off) - new Date(a.os || a.gef)) / 864e5));
  const med = w => { if (!w.length) return null; const s = [...w].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
  const fest = weg.filter(a => a.ak !== "Auktion"), auk = weg.filter(a => a.ak === "Auktion");
  const marktVon = a => { const j = MARKT.jahre.find(x => x.j === a.j); return j ? (["USA", "Kanada"].includes(a.la) ? j.us : j.eu) : null; };
  const abw = fest.map(a => a.dp && marktVon(a) ? (a.dp - marktVon(a)) / marktVon(a) * 100 : null).filter(x => x != null);
  const gesenkt = fest.filter(a => (preisAenderung(a) || {}).diff < 0).length;
  const zeile = a => {
    const pa = preisAenderung(a);
    return `<tr data-empf-detail="${esc(a.k)}"><td>${a.img ? `<img src="${esc(a.img)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : ""}</td>
      <td><b>${esc(a.t)}</b><br><span class="klein">${[a.j, a.km != null ? zahl(a.km) + " km" : "", a.ge, `${FLAGGE[a.la] || ""} ${esc(a.la)}`, esc(a.q)].filter(Boolean).join(" · ")}</span></td>
      <td><b>${a.p ? zahl(a.p) + " " + esc(a.w) : "?"}</b>${a.ak === "Auktion" ? "<br><span class='klein'>letztes Gebot</span>" : pa && pa.diff < 0 ? `<br><span class="gruen klein">vorher gesenkt ${pa.prozent} %</span>` : ""}</td>
      <td>${tageOnline(a)} Tage<br><span class="klein">weg seit ${datum(a.off)}</span></td></tr>`;
  };
  return `<div class="empf-kopf"><h2>🏁 Vermutlich verkauft</h2>
    <p>Autos, die von ihrer Seite verschwunden sind und <b>nicht</b> woanders wieder auftauchten – meistens heißt das: verkauft.
    So siehst du, zu welchen Preisen und wie schnell Autos wirklich weggehen. Bei Auktionen ist der letzte Stand das (ungefähre) Endgebot.</p>
    ${!weg.length ? `<p class="leer-hinweis">Noch keine verschwundenen Autos – die Liste füllt sich mit der Zeit.</p>` : `
    <div class="kennzahlen">
      <div><b>${weg.length}</b><span>verschwunden</span></div>
      ${fest.length ? `<div><b>${med(fest.map(tageOnline))} Tage</b><span>typisch online bis weg</span></div>` : ""}
      ${fest.length ? `<div><b>${Math.round(gesenkt / fest.length * 100)} %</b><span>hatten vorher den Preis gesenkt</span></div>` : ""}
      ${abw.length >= 3 ? `<div><b class="${med(abw) < 0 ? "gruen" : "rot"}">${med(abw) > 0 ? "+" : ""}${Math.round(med(abw))} %</b><span>Preis gegenüber dem Markt-Median</span></div>` : ""}
      ${auk.length ? `<div><b>${auk.length}</b><span>Auktionen beendet</span></div>` : ""}
    </div>
    <table class="verkauft">${weg.slice(0, 60).map(zeile).join("")}</table>`}
    <p class="klein">Schätzung: Ein Inserat kann auch aus anderen Gründen verschwinden (zurückgezogen, abgelaufen).</p></div>`;
}

// ================= Karten-Reiter (OpenStreetMap über Leaflet) =================
var KARTE = null, KARTEN_EBENE = null;
function leafletLaden(fertig) {
  if (window.L) return fertig();
  const css = document.createElement("link");
  css.rel = "stylesheet"; css.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
  document.head.appendChild(css);
  const js = document.createElement("script");
  js.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
  js.onload = fertig;
  js.onerror = () => { const b = $("empf"); if (b) b.insertAdjacentHTML("beforeend", `<p class="leer-hinweis">Die Karte konnte nicht geladen werden (keine Verbindung?).</p>`); };
  document.head.appendChild(js);
}
function kartenAnsicht(box) {
  if (!document.getElementById("karte-feld")) {
    box.innerHTML = `<div class="empf-kopf"><h2>🗺 Karte</h2><p>Alle Autos, die zu deinen Filtern passen. Farbe = Preis im Vergleich zum Markt:
      <span class="punkt" style="background:#16a34a"></span> deutlich günstiger <span class="punkt" style="background:#84cc16"></span> etwas günstiger
      <span class="punkt" style="background:#9ca3af"></span> normal/unbekannt <span class="punkt" style="background:#f97316"></span> teurer. Tippe auf einen Punkt.</p>
      <div id="karte-feld" class="karte-feld"></div><p class="klein" id="karte-info"></p></div>`;
  }
  leafletLaden(() => {
    if (!KARTE) {
      KARTE = L.map("karte-feld", {preferCanvas: true, worldCopyJump: true}).setView([45, -30], 3);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 18,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(KARTE);
    }
    if (KARTEN_EBENE) KARTEN_EBENE.remove();
    KARTEN_EBENE = L.layerGroup().addTo(KARTE);
    const gesehen = new Set(), punkte = [];
    (GEFILTERT || []).forEach(a => {
      if (!a.on || !a.ko || AUSGEBLENDET[a.k] || gesehen.has(a.gr)) return;
      gesehen.add(a.gr);
      const farbe = a.ab == null ? "#9ca3af" : a.ab <= -10 ? "#16a34a" : a.ab <= -3 ? "#84cc16" : a.ab >= 3 ? "#f97316" : "#9ca3af";
      L.circleMarker(a.ko, {radius: 7, color: "#fff", weight: 1.5, fillColor: farbe, fillOpacity: .9}).addTo(KARTEN_EBENE)
        .bindPopup(`<div class="karte-pop">${a.img ? `<img src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.remove()">` : ""}
          <b>${a.p ? zahl(a.p) + " " + esc(a.w) : "Preis?"}</b>${a.dp && a.dp !== a.e ? ` <small>(fertig ≈ ${zahl(a.dp)} €)</small>` : ""}<br>
          ${esc(a.t)}<br><small>${[a.j, a.km != null ? zahl(a.km) + " km" : "", esc(a.o || a.la)].filter(Boolean).join(" · ")}</small><br>
          <button type="button" class="k3" data-empf-detail="${esc(a.k)}">🔍 Details</button></div>`);
      punkte.push(a.ko);
    });
    if (HEIM && HEIM.lat != null) L.marker([HEIM.lat, HEIM.lon], {title: "Dein Wohnort"}).addTo(KARTEN_EBENE).bindPopup("🏠 " + esc(HEIM.name || "Wohnort"));
    if (punkte.length) KARTE.fitBounds(punkte, {padding: [20, 20], maxZoom: 9});
    setTimeout(() => KARTE.invalidateSize(), 50);
    const ohne = (GEFILTERT || []).filter(a => a.on && !a.ko).length;
    $("karte-info").textContent = `${punkte.length} Autos auf der Karte` + (ohne ? ` · ${ohne} ohne genauen Standort` : "");
  });
}

// ================= Als App (iPhone-Startbildschirm) =================
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => {});
var INSTALL_EREIGNIS = null;
window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); INSTALL_EREIGNIS = e; });
(() => {
  const istApp = (typeof navigator !== "undefined" && navigator.standalone) || (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches);
  const nl = document.querySelector(".neu-laden");
  if (istApp || !nl || !nl.insertAdjacentHTML) return;
  nl.insertAdjacentHTML("afterend", ` <button type="button" class="neu-laden" id="app-knopf">📲 Als App</button>`);
  document.getElementById("app-knopf").onclick = () => {
    if (INSTALL_EREIGNIS) { INSTALL_EREIGNIS.prompt(); return; }
    let p = document.getElementById("app-popup");
    if (!p) {
      document.body.insertAdjacentHTML("beforeend", `<div class="vgl-popup" id="app-popup"><div class="vgl-fenster imp-fenster">
        <button type="button" class="hp-zu vgl-zu" aria-label="Schließen">✕</button><h3>📲 Als App auf den Startbildschirm</h3>
        <p><b>iPhone (Safari):</b></p><ol><li>Unten auf das <b>Teilen-Symbol</b> tippen (Quadrat mit Pfeil nach oben).</li>
        <li>Nach unten scrollen und <b>„Zum Home-Bildschirm“</b> wählen.</li><li>Oben rechts <b>„Hinzufügen“</b>.</li></ol>
        <p><b>Android (Chrome):</b> Menü ⋮ → <b>„App installieren“</b> bzw. „Zum Startbildschirm hinzufügen“.</p>
        <p class="klein">Danach öffnet sich die Suche im Vollbild mit eigenem Symbol – ohne Browserleiste. Ohne Netz siehst du den zuletzt geladenen Stand.</p></div></div>`);
      p = document.getElementById("app-popup");
      p.addEventListener("click", e => { if (e.target === p || e.target.closest(".vgl-zu")) p.hidden = true; });
    }
    p.hidden = false;
  };
})();

// ================= Echtheits-Check =================
// a.ec (aus der Cloud): andere Inserate anderer Verkäufer mit gleichem Foto / Text / VIN
function marktPreis(a) { return a.e && a.ab != null ? a.e / (1 + a.ab / 100) : null; }
function echtheit(a) {
  const tr = a.ec || [];
  const gruende = [];
  let stufe = "";
  const billiger = tr.filter(x => x.e && a.e && x.e > a.e * 1.2);
  if (tr.length) stufe = "info";
  if (tr.length && a.ab != null && a.ab <= -20 && billiger.length) {
    stufe = "hoch";
    gruende.push(`gleiche ${[...new Set(billiger.flatMap(x => x.g))].join(" / ").replace(/gleiche[sr]? /g, "")} wie ein anderes Inserat, aber ${Math.round((1 - a.e / billiger[0].e) * 100)} % billiger`);
  }
  if (a.pa === "?" && a.ak !== "Auktion" && !/schaden|salvage|defekt|total/i.test(a.z || "")) {
    stufe = "hoch";
    gruende.push(`viel billiger als ähnliche Autos (≈ ${zahl(a.mw)} €) – zu gut, um wahr zu sein?`);
  }
  return {stufe, gruende, kurz: gruende[0] || "", treffer: tr};
}
function echtHinweis(a) {
  const ec = echtheit(a);
  if (ec.stufe === "hoch") return `<div class="echt hoch" title="Details unter „Details“">⚠️ Echtheit prüfen: ${esc(ec.kurz)}</div>`;
  if (ec.stufe === "info") return `<div class="echt info" title="Details unter „Details“">🔍 Fotos/Text auch bei ${ec.treffer.length === 1 ? "einem anderen Verkäufer" : ec.treffer.length + " anderen Verkäufern"}</div>`;
  return "";
}
function echtDetails(a) {
  const ec = echtheit(a);
  if (!ec.stufe) return "";
  return `<div class="echt-box ${ec.stufe}"><b>${ec.stufe === "hoch" ? "⚠️" : "🔍"} Echtheits-Check</b>
    ${ec.gruende.map(g => `<div>• ${esc(g)}</div>`).join("")}
    ${ec.treffer.length ? `<div class="klein">Dasselbe taucht hier auf:</div>` + ec.treffer.map(x => `<div>• <a href="${esc(x.l)}" target="_blank" rel="noopener">${esc(x.q)}</a>
      ${x.v ? "· " + esc(x.v) : ""} ${x.o ? "· " + esc(x.o) : ""} · ${x.p ? zahl(x.p) + " " + esc(x.w) : "ohne Preis"} <span class="klein">(${esc(x.g.join(", "))}${x.on ? "" : ", offline"})</span></div>`).join("") : ""}
    <div class="klein">Oft harmlos: Ein Importhändler bietet ein US-Auto an, das er erst noch kauft. Bei Betrug dagegen
      werden Fotos kopiert und ein sehr niedriger Preis angesetzt. Schutz: Auto nur ansehen, nie vorab zahlen,
      Fahrzeugpapiere und VIN vergleichen, Treuhand nutzen.</div></div>`;
}

// ================= Verhandlungs-Tipp =================
function tageOnline(a) {
  const s = a.os || a.gef;
  return s ? Math.max(0, Math.floor((Date.now() - new Date(s)) / 864e5)) : 0;
}
function verhandlung(a) {
  if (!a.on || !a.p || a.ak === "Auktion") return "";
  const tage = tageOnline(a);
  const senk = (a.pv || []).filter((x, i, l) => i && x.preis != null && l[i - 1].preis != null && x.preis < l[i - 1].preis).length;
  const g = [];
  let rabatt = 4;
  g.push("Üblicher Spielraum bei Gebrauchtwagen: ca. 3–5 %");
  if (a.ab != null && a.ab > 3) { const r = Math.min(10, a.ab / 2); rabatt += r; g.push(`Preis liegt ${a.ab} % über vergleichbaren Autos`); }
  if (a.ab != null && a.ab <= -15) { rabatt -= 2; g.push(`Schon deutlich unter dem Markt – wenig Luft, eher schnell zuschlagen`); }
  if (tage > 120) { rabatt += 5; g.push(`Steht schon ${tage} Tage – der Verkäufer wartet lange`); }
  else if (tage > 60) { rabatt += 3; g.push(`Steht schon ${tage} Tage`); }
  else if (tage > 30) { rabatt += 1; g.push(`Seit ${tage} Tagen online`); }
  if (senk) { rabatt += 2; g.push(`Preis wurde schon ${senk}× gesenkt – Verkäufer will verkaufen`); }
  if (a.wd) { rabatt += 2; g.push("Wurde gelöscht und neu eingestellt – lief offenbar nicht"); }
  const rep = reparatur(a);
  if (rep.posten.length) {
    rabatt += Math.min(6, rep.posten.length * 2);
    g.push(`Mängel als Argument: ${rep.posten.slice(0, 3).map(x => x.name).join(", ")}` + (rep.bis ? ` – Reparatur ca. ${zahl(rep.von)}–${zahl(rep.bis)} €` : ""));
  }
  rabatt = Math.max(2, Math.min(20, rabatt));
  const schritt = a.p >= 20000 ? 500 : 250;
  const ziel = Math.round(a.p * (1 - rabatt / 100) / schritt) * schritt;
  const start = Math.round(a.p * (1 - Math.min(25, rabatt * 1.6) / 100) / schritt) * schritt;
  const mp = marktPreis(a);
  return `<div class="verhandlung"><b>🤝 Verhandlungs-Tipp</b>
    <div class="vh-zahlen"><span>Einstieg<br><b>${zahl(start)} ${esc(a.w)}</b></span><span>Realistisches Ziel<br><b>${zahl(ziel)} ${esc(a.w)}</b></span><span>Angebot<br><b>${zahl(a.p)} ${esc(a.w)}</b></span></div>
    ${g.map(x => `<div>• ${esc(x)}</div>`).join("")}
    ${mp && a.w === "EUR" ? `<div class="klein">Vergleichbare Autos liegen im Mittel bei ca. ${zahl(Math.round(mp / 100) * 100)} €.</div>` : ""}
    <div class="klein">Schätzung aus Marktvergleich, Standzeit und Preisverlauf – keine Garantie.</div></div>`;
}

// ================= Seltenheit (Farbe, Ausstattung, Kombination) =================
let SELTEN = null;
function seltenDaten() {
  if (SELTEN) return SELTEN;
  const gr = new Map();
  AUTOS.forEach(a => { if (!gr.has(a.gr)) gr.set(a.gr, a); });
  const alle = [...gr.values()];
  const zaehl = f => { const m = {}; alle.forEach(a => { const k = f(a); if (k) m[k] = (m[k] || 0) + 1; }); return m; };
  SELTEN = {n: alle.length, farbe: zaehl(a => a.fa), au: {}, kombi: zaehl(a => a.fa && a.ge ? a.fa + "|" + a.ge + "|" + (a.va || "") : "")};
  alle.forEach(a => a.au.forEach(x => SELTEN.au[x] = (SELTEN.au[x] || 0) + 1));
  return SELTEN;
}
function seltenheit(a) {
  const s = seltenDaten(), r = [];
  if (s.n < 40) return r;
  const pz = n => n / s.n * 100;
  const fmt = v => v < 1 ? "unter 1" : v < 10 ? v.toFixed(1).replace(".", ",") : Math.round(v);
  if (a.fa && s.farbe[a.fa] && pz(s.farbe[a.fa]) <= 3) r.push({w: pz(s.farbe[a.fa]), t: `Farbe ${a.fa}: nur ${fmt(pz(s.farbe[a.fa]))} % aller ${KURZ}`});
  const k = a.fa && a.ge ? a.fa + "|" + a.ge + "|" + (a.va || "") : "";
  if (k && s.kombi[k] && s.kombi[k] <= 2 && s.n >= 300 && !(a.fa && pz(s.farbe[a.fa]) <= 3))
    r.push({w: pz(s.kombi[k]), t: `${a.fa} + ${a.ge}${a.va ? " + " + a.va : ""}: nur ${fmt(pz(s.kombi[k]))} %`});
  a.au.forEach(x => { const v = pz(s.au[x] || 0); if (v <= 4 && (BEGEHRT[x] || 0) >= 3) r.push({w: v, t: `${x}: nur ${fmt(v)} %`}); });
  return r.sort((x, y) => x.w - y.w).slice(0, 3);
}
function seltenText(a) {
  const r = seltenheit(a);
  return r.length ? `<div class="selten" title="Anteil an allen ${seltenDaten().n} ${KURZ}, die die Suche bisher gefunden hat">💎 Selten: ${r.map(x => esc(x.t)).join(" · ")}</div>` : "";
}

// ================= Wochen-Rückblick =================
function wochenAnsicht() {
  const jetzt = Date.now(), WOCHE = 7 * 864e5;
  const inWoche = (s, w) => s && jetzt - new Date(s) < WOCHE * (w + 1) && jetzt - new Date(s) >= WOCHE * w;
  const einmal = liste => { const m = new Map(); liste.forEach(a => { if (!m.has(a.gr)) m.set(a.gr, a); }); return [...m.values()]; };
  const sicht = AUTOS.filter(a => !AUSGEBLENDET[a.k]);
  const neu = einmal(sicht.filter(a => inWoche(a.gef, 0)));
  const neuVor = einmal(sicht.filter(a => inWoche(a.gef, 1)));
  const weg = einmal(sicht.filter(a => !a.on && !a.wn && inWoche(a.off, 0)));
  const senk = einmal(sicht.filter(a => a.on && (a.pv || []).some((x, i, l) => i && inWoche(x.datum, 0) && x.preis != null && l[i - 1].preis != null && x.preis < l[i - 1].preis)));
  const med = l => { const p = l.map(a => a.ab).filter(x => x != null).sort((x, y) => x - y); return p.length ? p[Math.floor(p.length / 2)] : null; };
  const tage = (typeof MARKT !== "undefined" && MARKT.tage) || [];
  let trend = "";
  if (tage.length >= 8) {
    const eu = tage.map(x => x.eu).filter(x => x), alt = eu[Math.max(0, eu.length - 8)], neuP = eu[eu.length - 1];
    if (alt && neuP) { const d = Math.round((neuP / alt - 1) * 1000) / 10; trend = `${d > 0 ? "📈 +" : d < 0 ? "📉 " : "➡️ "}${String(d).replace(".", ",")} % mittlerer Preis Europa zur Vorwoche`; }
  }
  const top = einmal(neu.filter(a => a.on && hatFotos(a))).map(a => [a, empfehlung(a)]).sort((x, y) => y[1].roh - x[1].roh).slice(0, 6);
  const senkTop = senk.map(a => { const l = a.pv.filter(x => x.preis != null); return [a, l[0].preis - l[l.length - 1].preis]; })
    .sort((x, y) => y[1] - x[1]).slice(0, 6);
  const zeile = (a, extra) => `<button type="button" class="wo-zeile" data-empf-detail="${esc(a.k)}">
    ${a.img && hatFotos(a) ? `<img loading="lazy" src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : `<span class="wo-ohne">🚗</span>`}
    <span><b>${esc(a.t)}</b><br><span class="klein">${[a.p ? zahl(a.p) + " " + esc(a.w) : "", a.km != null ? zahl(a.km) + " km" : "", (FLAGGE[a.la] || "") + " " + esc(a.la), esc(a.q)].filter(Boolean).join(" · ")}</span>${extra ? `<br>${extra}` : ""}</span></button>`;
  const vgl = neuVor.length ? ` <small>(Vorwoche ${neuVor.length})</small>` : "";
  return `<div class="empf-kopf"><h2>📅 Wochen-Rückblick ${KURZ}</h2>
    <p>Was sich in den letzten 7 Tagen getan hat (ausgeblendete Autos zählen nicht mit).</p>
    <div class="wo-zahlen">
      <div><b>${neu.length}</b>neu eingestellt${vgl}</div>
      <div><b>${weg.length}</b>verschwunden (vermutlich verkauft)</div>
      <div><b>${senk.length}</b>Preis gesenkt</div>
      <div><b>${einmal(sicht.filter(a => a.on)).length}</b>gerade online</div>
    </div>${trend ? `<p class="wo-trend">${trend}</p>` : ""}${neu.length > 0.8 * Math.max(1, einmal(sicht.filter(a => a.on)).length) ? `<p class="klein">Die Suche läuft erst seit Kurzem – deshalb zählt fast alles als „neu“. Ab nächster Woche ist der Rückblick aussagekräftig.</p>` : ""}</div>
    <div class="empf-kopf"><h3>⭐ Die besten Neuzugänge</h3>${top.length ? top.map(([a, e]) => zeile(a, `<span class="klein">Empfehlung ${e.punkte}/100${a.ab != null ? ` · ${a.ab > 0 ? "+" : ""}${a.ab} % zum Markt` : ""}</span>`)).join("") : `<p class="klein">Diese Woche nichts Neues.</p>`}</div>
    <div class="empf-kopf"><h3>📉 Größte Preissenkungen</h3>${senkTop.length ? senkTop.map(([a, d]) => zeile(a, `<span class="gruen">−${zahl(d)} ${esc(a.w)} seit dem ersten Preis</span>`)).join("") : `<p class="klein">Keine Preissenkungen diese Woche.</p>`}</div>
    <div class="empf-kopf"><h3>🏁 Verschwunden</h3>${weg.length ? weg.slice(0, 8).map(a => zeile(a, `<span class="klein">weg seit ${datum(a.off)} · ${tageOnline(a)} Tage online${a.ab != null ? ` · ${a.ab > 0 ? "+" : ""}${a.ab} % zum Markt` : ""}</span>`)).join("") + (weg.length > 8 ? `<p class="klein">… und ${weg.length - 8} weitere (siehe 📈 Markt)</p>` : "") : `<p class="klein">Diese Woche ist nichts verschwunden.</p>`}</div>`;
}

// ================= Besichtigungs-Checkliste (typische Schwachstellen) =================
const CHECK_ALLG = [
  ["Papiere", "Fahrgestellnummer (VIN) an Auto, Papieren und Inserat vergleichen"],
  ["Papiere", "Service-Nachweise / Rechnungen ansehen; bei US-Autos Carfax/AutoCheck und „Clean Title“"],
  ["Papiere", "Zwei Schlüssel vorhanden?"],
  ["Rost", "Rahmen (Längsträger) und Bodenbleche auf Rost prüfen – besonders bei Autos aus Schnee-/Salzgegenden"],
  ["Reifen", "Alter der Reifen (DOT-Nummer, älter als 6 Jahre = tauschen); Runflats sind teuer"],
  ["Elektrik", "Alle Warnleuchten gehen nach dem Start aus? Fenster, Spiegel, Sitze, Klima testen"],
  ["Probefahrt", "Kalt starten lassen; Geräusche beim Gasgeben/Bremsen; geradeaus fahren lassen"],
];
const CHECK_MODELL = {
  s6c7: [
    ["Motor", "Ölverbrauch fragen (bekannte Schwäche bei TFSI-Motoren) – Ölstand und Rauch beim Start ansehen"],
    ["Motor", "Wasserpumpe/Thermostat (3.0 TFSI) bzw. Turbolader-Ölleitungen (4.0 TFSI) schon gemacht?"],
    ["Motor", "Kaltstart: Rasseln = Steuerkette (beim S5 4.2 V8 teuer, Motor muss raus)"],
    ["Getriebe", "S tronic: ruckt beim Anfahren/Rangieren? Mechatronik & Getriebeöl-Service (alle 60.000 km) nachweisen lassen", "Autom"],
    ["Getriebe", "Schalter: Zweimassenschwungrad – Rasseln im Leerlauf, Kupplung rutscht?", "Schalt"],
    ["Antrieb", "Sportdifferenzial (falls vorhanden): Heulen/Knacken in Kurven? Ölwechsel nachweisbar?"],
    ["Fahrwerk", "Querlenker vorne (Klappern auf Kopfsteinpflaster) – typisch bei Audi"],
    ["Elektrik", "MMI, Kameras, Matrix-LED, Virtual Cockpit durchprobieren"],
  ],
  s4b8: [
    ["Motor", "Ölverbrauch fragen (bekannte Schwäche bei TFSI-Motoren) – Ölstand und Rauch beim Start ansehen"],
    ["Motor", "Wasserpumpe/Thermostat (3.0 TFSI) bzw. Turbolader-Ölleitungen (4.0 TFSI) schon gemacht?"],
    ["Motor", "Kaltstart: Rasseln = Steuerkette (beim S5 4.2 V8 teuer, Motor muss raus)"],
    ["Getriebe", "S tronic: ruckt beim Anfahren/Rangieren? Mechatronik & Getriebeöl-Service (alle 60.000 km) nachweisen lassen", "Autom"],
    ["Getriebe", "Schalter: Zweimassenschwungrad – Rasseln im Leerlauf, Kupplung rutscht?", "Schalt"],
    ["Antrieb", "Sportdifferenzial (falls vorhanden): Heulen/Knacken in Kurven? Ölwechsel nachweisbar?"],
    ["Fahrwerk", "Querlenker vorne (Klappern auf Kopfsteinpflaster) – typisch bei Audi"],
    ["Elektrik", "MMI, Kameras, Matrix-LED, Virtual Cockpit durchprobieren"],
  ],
  s4b9: [
    ["Motor", "Ölverbrauch fragen (bekannte Schwäche bei TFSI-Motoren) – Ölstand und Rauch beim Start ansehen"],
    ["Motor", "Wasserpumpe/Thermostat (3.0 TFSI) bzw. Turbolader-Ölleitungen (4.0 TFSI) schon gemacht?"],
    ["Motor", "Kaltstart: Rasseln = Steuerkette (beim S5 4.2 V8 teuer, Motor muss raus)"],
    ["Getriebe", "S tronic: ruckt beim Anfahren/Rangieren? Mechatronik & Getriebeöl-Service (alle 60.000 km) nachweisen lassen", "Autom"],
    ["Getriebe", "Schalter: Zweimassenschwungrad – Rasseln im Leerlauf, Kupplung rutscht?", "Schalt"],
    ["Antrieb", "Sportdifferenzial (falls vorhanden): Heulen/Knacken in Kurven? Ölwechsel nachweisbar?"],
    ["Fahrwerk", "Querlenker vorne (Klappern auf Kopfsteinpflaster) – typisch bei Audi"],
    ["Elektrik", "MMI, Kameras, Matrix-LED, Virtual Cockpit durchprobieren"],
  ],
  s5_8t: [
    ["Motor", "Ölverbrauch fragen (bekannte Schwäche bei TFSI-Motoren) – Ölstand und Rauch beim Start ansehen"],
    ["Motor", "Wasserpumpe/Thermostat (3.0 TFSI) bzw. Turbolader-Ölleitungen (4.0 TFSI) schon gemacht?"],
    ["Motor", "Kaltstart: Rasseln = Steuerkette (beim S5 4.2 V8 teuer, Motor muss raus)"],
    ["Getriebe", "S tronic: ruckt beim Anfahren/Rangieren? Mechatronik & Getriebeöl-Service (alle 60.000 km) nachweisen lassen", "Autom"],
    ["Getriebe", "Schalter: Zweimassenschwungrad – Rasseln im Leerlauf, Kupplung rutscht?", "Schalt"],
    ["Antrieb", "Sportdifferenzial (falls vorhanden): Heulen/Knacken in Kurven? Ölwechsel nachweisbar?"],
    ["Fahrwerk", "Querlenker vorne (Klappern auf Kopfsteinpflaster) – typisch bei Audi"],
    ["Elektrik", "MMI, Kameras, Matrix-LED, Virtual Cockpit durchprobieren"],
  ],
  s5b9: [
    ["Motor", "Ölverbrauch fragen (bekannte Schwäche bei TFSI-Motoren) – Ölstand und Rauch beim Start ansehen"],
    ["Motor", "Wasserpumpe/Thermostat (3.0 TFSI) bzw. Turbolader-Ölleitungen (4.0 TFSI) schon gemacht?"],
    ["Motor", "Kaltstart: Rasseln = Steuerkette (beim S5 4.2 V8 teuer, Motor muss raus)"],
    ["Getriebe", "S tronic: ruckt beim Anfahren/Rangieren? Mechatronik & Getriebeöl-Service (alle 60.000 km) nachweisen lassen", "Autom"],
    ["Getriebe", "Schalter: Zweimassenschwungrad – Rasseln im Leerlauf, Kupplung rutscht?", "Schalt"],
    ["Antrieb", "Sportdifferenzial (falls vorhanden): Heulen/Knacken in Kurven? Ölwechsel nachweisbar?"],
    ["Fahrwerk", "Querlenker vorne (Klappern auf Kopfsteinpflaster) – typisch bei Audi"],
    ["Elektrik", "MMI, Kameras, Matrix-LED, Virtual Cockpit durchprobieren"],
  ],
  bmw5f: [
    ["Motor", "N55 (535i): Elektrische Wasserpumpe und Thermostat getauscht? Fällt oft ab ca. 100.000 km aus – Rechnung fragen"],
    ["Motor", "Ölfiltergehäuse- und Ventildeckeldichtung: Ölgeruch nach Fahrt, Öl unten am Motor?"],
    ["Motor", "Rasseln beim Gaswegnehmen = Wastegate am Turbo (bekannt beim N55)"],
    ["Motor", "Kaltstart: Klackern/Rasseln in den ersten Sekunden (Steuerkette/Hydrostößel)?"],
    ["Getriebe", "Automatik (ZF 8HP): schaltet weich, kein Ruckeln; Getriebeölwechsel gemacht? (BMW sagt „lebenslang“ – besser alle 80.000 km)"],
    ["Antrieb", "xDrive: Knacken/Ruckeln beim Einparken mit Lenkeinschlag = Verteilergetriebe (Öl nicht gewechselt?)"],
    ["Fahrwerk", "Zugstreben/Querlenker vorne: Poltern, Lenkrad zittert beim Bremsen"],
    ["Elektrik", "iDrive, Kameras, Soft-Close, Standheizung (falls vorhanden) einmal durchprobieren"],
    ["Facelift", "EZ 2013: Facelift erkennt man an LED-Rückleuchten mit Lichtleitern und Blinkern in den Außenspiegeln"],
  ],
  bmw5g: [
    ["Motor", "B58 (540i): Kühlmittelverlust (Ausgleichsbehälter, Leitungen) – Kühlmittelstand und weiße Krusten prüfen"],
    ["Motor", "Ölfiltergehäuse- und Ventildeckeldichtung: Ölgeruch, feuchte Stellen unten am Motor?"],
    ["Getriebe", "Automatik (ZF 8HP): schaltet weich, kein Ruckeln beim Anfahren/Rückschalten"],
    ["Antrieb", "xDrive: Knacken beim Rangieren mit Lenkeinschlag (Verteilergetriebe)?"],
    ["Elektrik", "Assistenten (ACC, Spurhalter), Kameras, Display-Schlüssel, Gestensteuerung testen"],
    ["Service", "Inspektionen laut BMW-Servicehistorie (im Fahrzeug unter Fahrzeugstatus/Service einsehbar)"],
    ["Fahrwerk", "Luftfederung hinten (Touring): steht das Auto morgens schief?"],
  ],
  c5: [
    ["Lenkung", "Lenkradschloss (Column Lock): Startet er immer? Meldung „Service Column Lock“ = bekannter Fehler – wurde er behoben/überbrückt?"],
    ["Anzeigen", "Kombiinstrument: Fallen Zeiger oder Anzeige aus? (Schrittmotoren/Instrument oft defekt)"],
    ["Tank", "Tankanzeige stimmt? Tankgeber fallen bei der C5 oft aus"],
    ["Licht", "Klappscheinwerfer gehen beide sauber auf und zu (Motor-Zahnräder verschleißen)"],
    ["Dach", "Targa-Dach / Verdeck dicht? Wasserflecken im Fußraum oder Kofferraum"],
    ["Antrieb", "Brummen beim Rollen kann vom Kardanrohr (Torque Tube) kommen – Lager prüfen"],
    ["Motor", "Ölverbrauch fragen; blauer Rauch beim Start? Ölstand ansehen"],
    ["Getriebe", "Schalter: Kupplung trennt sauber, Gänge rasten ohne Kratzen (Kupplungshydraulik/Nehmerzylinder)", "Schalt"],
    ["Getriebe", "Automatik: schaltet weich, kein Rutschen beim Beschleunigen (4L60E)", "Autom"],
    ["Innenraum", "Fahrersitz-Wange abgenutzt? Leder/Polster sind ein guter Hinweis auf echte km"],
  ],
  c6: [
    ["Motor", "Schwingungsdämpfer (Harmonic Balancer) eiert? Bei laufendem Motor von vorne die Riemenscheibe ansehen"],
    ["Motor", "Z06 (LS7): Ventilführungen verschleißen – Nachweis über Prüfung/Tausch der Zylinderköpfe fragen!", "Z06"],
    ["Lenkung", "Lenkradschloss (2005–2007): startet er zuverlässig? Rückruf erledigt?"],
    ["Elektrik", "Elektrische Türöffner funktionieren; schwache Batterie macht Ärger – notfalls Not-Entriegelung zeigen lassen"],
    ["Innenraum", "Armaturenbrett-Leder wellt/schrumpft? Sitzwangen abgenutzt?"],
    ["Getriebe", "Automatik (6L80): Ruckeln oder Vibrieren bei 50–80 km/h (Wandler-Shudder)", "Autom"],
    ["Getriebe", "Schalter: Kupplung und Ausrücklager – Geräusche beim Treten? Gänge rasten sauber?", "Schalt"],
    ["Dach", "Targa-Dach knarzt/undicht?"],
    ["Antrieb", "Brummen beim Rollen kann vom Kardanrohr (Torque Tube) kommen"],
    ["Auspuff", "Klappenauspuff (NPP): öffnen die Klappen? (Unterdruckschläuche)", "Klappen"],
  ],
  s197: [
    ["Getriebe", "Schalter (MT82): Gänge 1–2 und 3–4 hakelig oder kratzend, vor allem kalt? Bekannte Schwäche", "Schalt"],
    ["Getriebe", "Kupplung/Hydraulik: Pedal bleibt nicht hängen, kein Rutschen bei Vollgas", "Schalt"],
    ["Getriebe", "Automatik (6R80): schaltet weich, kein Ruckeln", "Autom"],
    ["Motor", "Coyote-Motor: Tickern im Leerlauf ist meist harmlos – lautes Klopfen nicht; Ölverbrauch fragen"],
    ["Motor", "Undichte Stelle am Thermostatgehäuse / Wasserpumpe (Kühlmittelgeruch, Flecken)?"],
    ["Antrieb", "Hinterachse: Heulen oder Klacken beim Gaswechsel (Differenzial, Gelenkwelle)"],
    ["Karosserie", "Rost an Kofferraumklappe-Unterkante, Radläufen und unter den Türen"],
    ["Elektrik", "Blinker-/Lichtschalter, Fensterheber und Klimabedienteil funktionieren"],
    ["Innenraum", "Sitzwange Fahrersitz und Lenkrad abgenutzt? (Hinweis auf echte km)"],
    ["Tuning", "Software/Tuning (z. B. Tuner, Krümmer, Kompressor)? Für TÜV und Versicherung eintragungspflichtig"],
  ],
  c7z06: [
    ["Felgen", "Felgen auf Risse prüfen (innen!) – bei der C7 Z06 bekanntes Problem"],
    ["Motor", "Überhitzung auf der Rennstrecke (vor allem 2015–2016): Rennstrecken-Einsatz fragen, Kühlung nachgerüstet?"],
    ["Getriebe", "Automatik (8L90): Ruckeln/Vibrieren beim Schalten? Wurde das Getriebeöl nach GM-Vorgabe getauscht?", "Autom"],
    ["Getriebe", "Schalter: Kupplung bei Rennstrecken-Autos verschlissen?", "Schalt"],
    ["Fahrwerk", "Magnetic-Ride-Dämpfer dicht, keine Fahrwerks-Fehlermeldung"],
    ["Bremsen", "Carbon-Keramik-Bremsen: Zustand der Scheiben – sehr teuer im Tausch", "Carbon-Keramik"],
    ["Karosserie", "Frontsplitter/Unterboden aufgesetzt? Carbon-Teile beschädigt?"],
    ["Elektrik", "Infotainment (MyLink), Kameras und Head-up testen; Batterie hält?"],
    ["Dach", "Targa-Dach knarzt?"],
  ],
};
CHECK_MODELL.s550 = [
  ["Getriebe", "Schalter (MT82/MT82-D4): Gänge hakelig oder kratzend, vor allem kalt? Bekannte Schwäche", "Schalt"],
  ["Getriebe", "Automatik (6R80 bis 2017, 10R80 ab 2018): harte Schaltstöße oder Ruckeln zwischen 1.–3. Gang?", "Autom"],
  ["Motor", "Coyote Gen3 (ab 2018): Ölverbrauch fragen; Tickern im Leerlauf meist harmlos, lautes Klopfen nicht"],
  ["Motor", "GT350 (5.2 Voodoo): Ölverbrauch/Motortausch in der Historie? Rechnungen verlangen"],
  ["Antrieb", "Hinterachse: Heulen oder Klacken beim Gaswechsel (Differenzial, Achswellen)"],
  ["Fahrwerk", "MagneRide (falls vorhanden): Fehlermeldung, Dämpfer dicht?"],
  ["Karosserie", "Frontschürze/Unterboden aufgesetzt? Lack an der Haube (Steinschläge)"],
  ["Papiere", "US-Import: Umbau auf EU-Beleuchtung und Einzelabnahme dokumentiert?"],
  ["Tuning", "Software/Kompressor/Abgasanlage? Für TÜV und Versicherung eintragungspflichtig"],
];
CHECK_MODELL.bmw5d = [
  ["Motor", "N57 (530d/535d): Steuerkette sitzt hinten – Rasseln beim Kaltstart? Bei frühen Motoren (2010–2012) Tausch nachfragen"],
  ["Motor", "AGR-Kühler: Rückruf erledigt? Kühlmittelverlust oder weißer Rauch?"],
  ["Motor", "Dieselpartikelfilter (DPF) und AGR-Ventil: viel Kurzstrecke? Fehlermeldungen auslesen lassen"],
  ["Motor", "Turbolader: Pfeifen, Ölverlust, Leistungsloch? (M550d: drei Lader – teuer)"],
  ["Motor", "Ölfiltergehäuse- und Ventildeckeldichtung: Ölgeruch, Öl unten am Motor?"],
  ["Getriebe", "Automatik (ZF 8HP): schaltet weich, kein Ruckeln; Getriebeölwechsel gemacht? (besser alle 80.000 km)"],
  ["Antrieb", "xDrive: Knacken beim Einparken mit Lenkeinschlag = Verteilergetriebe"],
  ["Fahrwerk", "Zugstreben/Querlenker vorne: Poltern, Lenkrad zittert beim Bremsen"],
  ["Elektrik", "iDrive, Kameras, Soft-Close, Standheizung durchprobieren"],
];
CHECK_MODELL.s4b5 = [
  ["Motor", "Zahnriemen + Wasserpumpe (alle ca. 90.000 km / 5 Jahre): Rechnung verlangen – Riss = Motorschaden"],
  ["Motor", "Turbolader (K03): blauer Rauch beim Gasgeben, Ölverlust, Pfeifen? Oft schon getauscht – Rechnung fragen"],
  ["Motor", "Ventildeckeldichtungen und Kurbelgehäuseentlüftung: Öl an Krümmern / Brandgeruch?"],
  ["Motor", "Ladedruckverlust (Schläuche, Schubumluftventil): zieht er gleichmäßig bis Drehzahl 6.000?"],
  ["Getriebe", "6-Gang-Schalter: Kupplung und Zweimassenschwungrad – Rutschen, Rasseln im Leerlauf?", "Schalt"],
  ["Getriebe", "Tiptronic (5HP19): ruckt beim Schalten? Ölwechsel gemacht?", "Autom"],
  ["Fahrwerk", "Querlenker vorne (Klappern) und Antriebswellen-Manschetten"],
  ["Karosserie", "Rost an Radläufen, Schwellern, Wagenheberaufnahmen und Kofferraumboden – Auto ist über 20 Jahre alt"],
  ["Original", "Echter S4? Fahrgestellnummer (Typ 8D, Motorkennbuchstabe AGB/AZB) und Ausstattung prüfen – keine A4-Umbauten"],
];
function checkPunkte(a) {
  const modell = (CHECK_MODELL[PROF] || []).filter(x => !x[2] || (x[2] === "Schalt" && /schalt/i.test(a.ge || "")) ||
    (x[2] === "Autom" && /autom/i.test(a.ge || "")) || (x[2] === "Z06" && /z06/i.test((a.va || "") + " " + a.t)) ||
    a.au.some(y => y.includes(x[2])));
  return [...modell, ...CHECK_ALLG];
}
function checkliste(a) {
  if (!a.on) return "";
  let h = {};
  try { h = JSON.parse(localStorage.getItem("check-" + a.k) || "{}"); } catch (e) {}
  const punkte = checkPunkte(a), fertig = punkte.filter((_, i) => h[i]).length;
  return `<details class="checkliste"><summary>🔧 Besichtigungs-Checkliste ${KURZ} <span class="klein">(${fertig}/${punkte.length} abgehakt)</span></summary>
    <p class="klein">Typische Schwachstellen dieses Modells – zum Abhaken bei der Besichtigung. Wird in diesem Browser gespeichert.</p>
    ${punkte.map((x, i) => { const ko = checkKosten(x[1]); return `<label class="chk"><input type="checkbox" data-chk="${esc(a.k)}" data-i="${i}"${h[i] ? " checked" : ""}><span><b>${esc(x[0])}:</b> ${esc(x[1])}${ko ? ` <span class="ko">falls defekt ≈ ${ko}</span>` : ""}</span></label>`; }).join("")}
  </details>`;
}
document.addEventListener("change", e => {
  const c = e.target.closest && e.target.closest("[data-chk]");
  if (!c) return;
  const k = c.dataset.chk;
  let h = {};
  try { h = JSON.parse(localStorage.getItem("check-" + k) || "{}"); } catch (x) {}
  if (c.checked) h[c.dataset.i] = 1; else delete h[c.dataset.i];
  try { localStorage.setItem("check-" + k, JSON.stringify(h)); } catch (x) {}
  const s = c.closest("details") && c.closest("details").querySelector("summary .klein");
  if (s) s.textContent = `(${Object.keys(h).length}/${c.closest("details").querySelectorAll("[data-chk]").length} abgehakt)`;
});

// ================= Reparaturkosten (grobe Werkstatt-Schätzung Deutschland, inkl. Arbeit) =================
// [von, bis] in Euro; je Modell abweichende Werte in REP_MODELL
CHECK_MODELL.s7c7 = CHECK_MODELL.s6c7;
const REP_KOSTEN = {
  "Rost": [300, 3000, "je nach Stelle – am Rahmen deutlich teurer"],
  "Undichtigkeit / Ölverlust": [200, 1500, "z. B. Ölwannen- oder Ventildeckeldichtung"],
  "Kontrollleuchte an": [100, 1500, "erst Fehlerspeicher auslesen lassen (ca. 50–100 €)"],
  "Etwas defekt / funktioniert nicht": [100, 1000, "hängt stark vom Teil ab"],
  "Reparatur nötig": [300, 2500, "Verkäufer genau fragen, was"],
  "Geräusche": [200, 2000, "von Lager/Auspuff bis Getriebe alles möglich"],
  "Lackschäden / Kratzer / Dellen": [300, 2500, "Kunststoff-Karosserie: Smart-Repair oft günstig"],
  "Risse / Verschleiß innen": [200, 1200, "z. B. Fahrersitz neu beziehen"],
  "Unfall/Schaden erwähnt": [1000, 8000, "nur mit Gutachten einschätzbar"],
  "Flut-/Hagel-/Feuerschaden": [2000, 15000, "oft Elektrik-Folgeschäden – Finger weg, wenn unklar"],
  "Kein/abgelaufener TÜV": [150, 1500, "HU-Gebühr plus was dabei auffällt"],
  "Projekt / Bastlerfahrzeug": [3000, 15000, "sehr unsicher"],
  "Läuft nicht / springt nicht an": [300, 8000, "von Batterie bis Motorschaden"],
  "Rauch/Qualm": [500, 6000, "Ventilschaftdichtungen bis Motorüberholung"],
  "Lenkradschloss (bekanntes C5-Problem)": [150, 700, "Überbrückung oder neues Schloss"],
  "Reifen": [800, 1500, "Satz Reifen inkl. Montage"],
  "Bremsen": [400, 1200, "Scheiben + Beläge"],
  "Kupplung": [1500, 2500, "Kupplung inkl. Einbau"],
  "Batterie": [150, 300, ""],
  "Wasserpumpe": [400, 900, "inkl. Kühlmittel"],
};
const REP_MODELL = {
  bmw5f: {"Reifen": [800, 1400], "Wasserpumpe": [900, 1500], "Bremsen": [600, 1200]},
  bmw5g: {"Reifen": [900, 1600], "Bremsen": [700, 1400], "Wasserpumpe": [700, 1300]},
  c6: {"Kupplung": [1800, 3000], "Reifen": [900, 1700]},
  s197: {"Kupplung": [1200, 2200], "Reifen": [700, 1300], "Wasserpumpe": [400, 800]},
  c7z06: {"Kupplung": [2000, 3500], "Reifen": [1400, 2400], "Bremsen": [800, 2000], "Wasserpumpe": [600, 1200]},
};
REP_MODELL.s550 = {"Kupplung": [1500, 2600], "Reifen": [900, 1600], "Bremsen": [600, 1400]};
REP_MODELL.bmw5d = REP_MODELL.bmw5f;
REP_MODELL.s4b5 = {"Kupplung": [1200, 2200], "Reifen": [500, 1000], "Wasserpumpe": [700, 1300]};
const REP_RISIKO = {"Salvage/Rebuilt-Titel": "Wertabschlag ca. 20–40 % beim Weiterverkauf", "Kilometerstand unklar": "Wert schwer einzuschätzen – Nachweise verlangen"};
function reparatur(a) {
  const posten = [], hinweise = [];
  let von = 0, bis = 0;
  ((a.mk && a.mk.ma) || []).forEach(([name, beleg]) => {
    let k = REP_KOSTEN[name];
    if (!k) { if (REP_RISIKO[name]) hinweise.push({name, text: REP_RISIKO[name], beleg}); return; }
    const m = (REP_MODELL[PROF] || {})[name];
    let v = m ? m[0] : k[0], b = m ? m[1] : k[1], info = k[2];
    if (name === "Bremsen" && a.au.some(x => /keramik/i.test(x))) { v = 5000; b = 15000; info = "Carbon-Keramik-Scheiben sind sehr teuer"; }
    posten.push({name, von: v, bis: b, info, beleg});
    von += v; bis += b;
  });
  return {posten, hinweise, von, bis};
}
function reparaturHinweis(a) {
  if (!a.on) return "";
  const r = reparatur(a);
  return r.von >= 300 ? `<div class="rep-hinweis" title="Grobe Schätzung aus den im Inserat genannten Mängeln – siehe Details">🔧 + ca. ${zahl(r.von)}–${zahl(r.bis)} € Reparaturen</div>` : "";
}
function reparaturBox(a) {
  if (!a.on) return "";
  const r = reparatur(a);
  if (!r.posten.length && !r.hinweise.length) return "";
  const basis = a.imp ? a.imp.gesamt : a.e;
  return `<div class="rep-box"><b>💶 Was die genannten Mängel kosten könnten</b>
    ${r.posten.map(p => `<div class="rep-zeile"><span>${esc(p.name)}${p.info ? `<br><span class="klein">${esc(p.info)}</span>` : ""}${p.beleg ? `<br><span class="klein beleg">„${esc(p.beleg)}“</span>` : ""}</span><b>${zahl(p.von)}–${zahl(p.bis)} €</b></div>`).join("")}
    ${r.hinweise.map(p => `<div class="rep-zeile"><span>⚠️ ${esc(p.name)}<br><span class="klein">${esc(p.text)}</span></span><b>?</b></div>`).join("")}
    ${r.posten.length > 1 ? `<div class="rep-zeile summe"><span>Zusammen</span><b>${zahl(r.von)}–${zahl(r.bis)} €</b></div>` : ""}
    ${basis && r.posten.length ? `<div class="rep-zeile summe"><span>Preis ${a.imp ? "fertig in DE " : ""}+ Reparaturen</span><b>${zahl(Math.round((basis + r.von) / 100) * 100)}–${zahl(Math.round((basis + r.bis) / 100) * 100)} €</b></div>` : ""}
    <div class="klein">Grobe Werkstattpreise in Deutschland inkl. Arbeit, erkannt aus dem Inseratstext. Vor dem Kauf genau nachfragen
      oder einen Gutachter mitnehmen – manchmal ist es weniger schlimm, manchmal mehr.</div></div>`;
}
// Kosten für die Punkte der Besichtigungs-Checkliste (falls der Punkt nicht in Ordnung ist)
const CHECK_KOSTEN = [
  [/Lenkradschloss/, "150–700 €"], [/Kombiinstrument/, "300–800 €"], [/Tankgeber|Tankanzeige/, "400–900 €"],
  [/Klappscheinwerfer/, "100–300 € je Seite"], [/Targa-Dach \/ Verdeck dicht|Targa-Dach knarzt\/undicht/, "100–600 € (Dichtungen)"],
  [/Kardanrohr/, "600–1.200 €"], [/Kupplung trennt|Kupplung und Ausrücklager|Kupplung bei Rennstrecken/, PROF === "c7z06" ? "2.000–3.500 €" : "1.500–3.000 €"],
  [/4L60E/, "2.000–3.500 € (Getriebe-Überholung)"], [/Fahrersitz-Wange|Sitzwangen/, "300–800 €"],
  [/Schwingungsdämpfer/, "400–800 €"], [/Ventilführungen/, "3.000–6.000 € (Zylinderköpfe)"], [/Türöffner/, "100–400 €"],
  [/Armaturenbrett-Leder/, "800–2.000 €"], [/6L80/, "300–2.500 € (Ölspülung bis Wandler)"], [/Klappenauspuff/, "50–300 €"],
  [/Felgen auf Risse/, "500–1.200 € je Felge"], [/Überhitzung/, "500–1.500 € (Kühlung nachrüsten), Motorschaden deutlich mehr"],
  [/8L90/, "300–500 € (Ölspülung nach GM-Vorgabe)"], [/Magnetic-Ride/, "600–1.200 € je Dämpfer"],
  [/Carbon-Keramik/, "5.000–15.000 €"], [/Frontsplitter/, "300–1.500 €"], [/Reifen \(DOT/, PROF === "c7z06" ? "1.400–2.400 €" : "800–1.700 €"],
  [/Rahmen \(Längsträger\)/, "500–5.000 €"], [/MT82/, "300–2.500 € (Getriebeöl bis Synchronringe)"],
  [/Kupplung\/Hydraulik/, "1.200–2.200 €"], [/6R80/, "300–2.000 €"], [/Coyote-Motor/, "0–1.500 €"],
  [/Thermostatgehäuse/, "250–700 €"], [/Hinterachse: Heulen/, "400–2.000 €"], [/Kofferraumklappe-Unterkante/, "300–1.500 €"], [/Ölverbrauch/, "0–4.000 € (je nach Ursache)"],
];
function checkKosten(text) { const t = CHECK_KOSTEN.find(x => x[0].test(text)); return t ? t[1] : ""; }

// ================= Wunschauto: Was gibt es, was kostet es, wie lange warten? =================
var WUNSCH = {};
try { WUNSCH = JSON.parse(localStorage.getItem("wunsch-" + PROF) || "{}"); } catch (e) {}
function wunschPreis(a) { return a.imp ? a.imp.gesamt : a.e; }
function wunschFarben() { return Array.isArray(WUNSCH.fa) ? WUNSCH.fa : WUNSCH.fa ? [WUNSCH.fa] : []; }
function wunschKriterien() {
  const w = WUNSCH, k = [];
  if (w.ge) k.push(["Getriebe", a => w.ge === "s" ? /schalt/i.test(a.ge || "") : /autom/i.test(a.ge || "")]);
  if (w.va) k.push([w.va, a => (a.va || "") === w.va]);
  if (w.pmax) k.push([`bis ${zahl(+w.pmax)} €`, a => wunschPreis(a) != null && wunschPreis(a) <= +w.pmax]);
  if (w.kmmax) k.push([`bis ${zahl(+w.kmmax)} km`, a => a.km != null && a.km <= +w.kmmax]);
  if (w.jvon) k.push([`ab ${w.jvon}`, a => a.j && a.j >= +w.jvon]);
  if (w.jbis) k.push([`bis ${w.jbis}`, a => a.j && a.j <= +w.jbis]);
  const farben = wunschFarben();
  // Farbe unbekannt -> zählt als "fehlt" (Auto landet bei "fast passend" statt ganz zu verschwinden)
  if (farben.length) k.push([farben.join("/"), a => farben.includes(a.fa)]);
  if (w.eu) k.push(["in Europa", a => !["USA", "Kanada"].includes(a.la)]);
  if (w.ohneSchaden) k.push(["ohne Schaden", a => !/schaden|salvage|defekt|total/i.test(a.z || "")]);
  (w.au || []).forEach(x => k.push([x, a => a.au.includes(x)]));
  return k;
}
function wunschAnsicht() {
  const w = WUNSCH;
  const werte = f => [...new Set(AUTOS.map(f).filter(Boolean))].sort();
  const jahre = werte(a => a.j);
  const ausst = Object.entries(BEGEHRT).filter(([x, p]) => p > 0 && AUTOS.some(a => a.au.includes(x))).sort((x, y) => y[1] - x[1]).map(x => x[0]);
  const opt = (liste, wert, leer) => `<option value="">${leer}</option>` + liste.map(x => `<option${String(x) === String(wert || "") ? " selected" : ""}>${esc(x)}</option>`).join("");
  return `<div class="empf-kopf"><h2>🎯 Wunschauto</h2>
    <p>Stell dein Traumauto zusammen. Du siehst sofort, wie viele es gerade gibt, was sie kosten, welche <b>fast</b> passen
      und wie lange man auf ein neues warten muss. Dein Wunsch bleibt gespeichert – neue passende Autos werden oben im Reiter gezählt.</p>
    <div class="fgrid wunsch-form">
      <label>Getriebe<select data-w="ge"><option value="">egal</option><option value="s"${w.ge === "s" ? " selected" : ""}>Schaltgetriebe</option><option value="a"${w.ge === "a" ? " selected" : ""}>Automatik</option></select></label>
      <label>Karosserie / Variante<select data-w="va">${opt(werte(a => a.va), w.va, "egal")}</select></label>
      <label>Preis fertig in DE bis (€)<input class="zahl" type="number" step="1000" data-w="pmax" value="${esc(w.pmax || "")}" placeholder="egal"></label>
      <label>km bis<input class="zahl" type="number" step="10000" data-w="kmmax" value="${esc(w.kmmax || "")}" placeholder="egal"></label>
      <label>Baujahr ab<select data-w="jvon">${opt(jahre, w.jvon, "egal")}</select></label>
      <label>Baujahr bis<select data-w="jbis">${opt(jahre, w.jbis, "egal")}</select></label>
      <label class="chk"><input type="checkbox" data-w="eu"${w.eu ? " checked" : ""}><span>nur in Europa</span></label>
      <label class="chk"><input type="checkbox" data-w="ohneSchaden"${w.ohneSchaden !== false ? " checked" : ""}><span>ohne Schaden</span></label>
    </div>
    <div class="wunsch-ausst"><span class="klein">Farbe (eine davon):</span>${werte(a => a.fa).map(x => `<button type="button" class="chip${wunschFarben().includes(x) ? " an" : ""}" data-w-fa="${esc(x)}">${esc(x)}</button>`).join("")}</div>
    <div class="wunsch-ausst"><span class="klein">Muss haben:</span>${ausst.map(x => `<button type="button" class="chip${(w.au || []).includes(x) ? " an" : ""}" data-w-au="${esc(x)}">${esc(x)}</button>`).join("")}</div>
  </div><div id="w-erg"></div>`;
}
function wunschTreffer() {
  if (WUNSCH.ohneSchaden === undefined) WUNSCH.ohneSchaden = true;
  const k = wunschKriterien();
  const einmal = l => { const m = new Map(); l.forEach(a => { if (!m.has(a.gr)) m.set(a.gr, a); }); return [...m.values()]; };
  const basis = AUTOS.filter(a => !AUSGEBLENDET[a.k] && (!NUR_MIT_FOTOS() || !a.on || hatFotos(a)));
  const pass = [], fast = [];
  basis.forEach(a => {
    const fehlt = k.filter(x => !x[1](a)).map(x => x[0]);
    if (!fehlt.length) pass.push(a); else if (fehlt.length === 1 && a.on && k.length >= 2) fast.push([a, fehlt[0]]);
  });
  return {k, alle: einmal(pass), on: einmal(pass.filter(a => a.on)), fast};
}
function wunschZahl() {
  const z = $("wunsch-zahl");
  if (!z) return;
  if (!Object.keys(WUNSCH).some(x => WUNSCH[x] && (!Array.isArray(WUNSCH[x]) || WUNSCH[x].length) && x !== "ohneSchaden")) { z.textContent = ""; return; }
  const t = wunschTreffer();
  const neu = t.on.filter(a => istNeuSeitBesuch(a)).length;
  z.textContent = neu ? `(${neu} neu)` : `(${t.on.length})`;
}
function wunschErgebnis() {
  const box = document.getElementById("w-erg");
  if (!box) return;
  const t = wunschTreffer();
  const preise = t.on.map(wunschPreis).filter(x => x != null).sort((x, y) => x - y);
  // Wartezeit: wie oft tauchten passende Autos neu auf?
  const start = Math.min(...AUTOS.map(a => +new Date(a.gef)).filter(x => x));
  const tageDaten = (Date.now() - start) / 864e5;
  const erstFund = AUTOS.filter(a => a.gef).map(a => +new Date(a.gef)).sort((x, y) => x - y);
  const startTag = erstFund.length ? erstFund[0] + 864e5 : Date.now();      // Fund am ersten Tag = alter Bestand
  const neuSeit = t.alle.filter(a => +new Date(a.gef) > startTag).length;
  let warten;
  if (tageDaten < 14) warten = `Für eine Wartezeit-Schätzung braucht die Suche noch etwas Zeit (läuft seit ${Math.round(tageDaten) <= 1 ? "1 Tag" : Math.round(tageDaten) + " Tagen"}). Ab ca. ${datum(new Date(start + 14 * 864e5).toISOString())} steht hier, wie oft ein passendes Auto neu auftaucht.`;
  else if (!neuSeit) warten = `In den letzten ${Math.round(tageDaten)} Tagen kam kein passendes Auto neu dazu – sehr selten! Wenn eins kommt, schnell sein.`;
  else { const alle = (tageDaten - 1) / neuSeit; warten = alle < 1.5 ? `Fast täglich kommt ein passendes Auto neu dazu – du kannst wählerisch sein.` : `Etwa <b>alle ${Math.round(alle)} Tage</b> kommt ein passendes Auto neu dazu (${neuSeit} in ${Math.round(tageDaten)} Tagen).`; }
  const top = t.on.map(a => [a, empfehlung(a)]).sort((x, y) => y[1].roh - x[1].roh).slice(0, 8);
  const zeile = (a, extra) => `<button type="button" class="wo-zeile" data-empf-detail="${esc(a.k)}">
    ${a.img && hatFotos(a) ? `<img loading="lazy" src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : `<span class="wo-ohne">🚗</span>`}
    <span><b>${esc(a.t)}</b><br><span class="klein">${[wunschPreis(a) != null ? zahl(wunschPreis(a)) + " € fertig" : "", a.km != null ? zahl(a.km) + " km" : "", (FLAGGE[a.la] || "") + " " + esc(a.la)].filter(Boolean).join(" · ")}</span>${extra ? `<br>${extra}` : ""}</span></button>`;
  const fastL = t.fast.sort((x, y) => empfehlung(y[0]).roh - empfehlung(x[0]).roh);
  const fastGr = new Set(), fastE = fastL.filter(([a]) => !fastGr.has(a.gr) && fastGr.add(a.gr)).slice(0, 6);
  box.innerHTML = `<div class="empf-kopf"><div class="wo-zahlen">
      <div><b>${t.on.length}</b>passen gerade</div>
      <div><b>${preise.length ? zahl(preise[0]) + " €" : "–"}</b>günstigstes (fertig in DE)</div>
      <div><b>${preise.length ? zahl(preise[Math.floor(preise.length / 2)]) + " €" : "–"}</b>typischer Preis</div>
      <div><b>${t.alle.length - t.on.length}</b>schon verschwunden</div>
    </div><p>⏱ ${warten}</p></div>
    <div class="empf-kopf"><h3>✅ Passen genau (beste zuerst)</h3>${top.length ? top.map(([a, e]) => zeile(a, `<span class="klein">Empfehlung ${e.punkte}/100</span>`)).join("") : `<p class="klein">Gerade kein Auto, das alles erfüllt.</p>`}</div>
    ${fastE.length ? `<div class="empf-kopf"><h3>🤏 Fast passend – nur eins fehlt</h3>${fastE.map(([a, f]) => zeile(a, `<span class="orange">fehlt: ${esc(f)}</span>`)).join("")}</div>` : ""}`;
}
function wunschSichern() {
  try { localStorage.setItem("wunsch-" + PROF, JSON.stringify(WUNSCH)); } catch (e) {}
  wunschErgebnis();
  wunschZahl();
}
document.addEventListener("change", e => {
  const f = e.target.closest && e.target.closest("[data-w]");
  if (!f) return;
  WUNSCH[f.dataset.w] = f.type === "checkbox" ? f.checked : f.value;
  wunschSichern();
});
document.addEventListener("click", e => {
  const c = e.target.closest && e.target.closest("[data-w-au], [data-w-fa]");
  if (!c) return;
  const feld = c.dataset.wFa != null ? "fa" : "au", x = feld === "fa" ? c.dataset.wFa : c.dataset.wAu;
  const l = feld === "fa" ? wunschFarben() : (WUNSCH.au || []);
  WUNSCH[feld] = l.includes(x) ? l.filter(y => y !== x) : [...l, x];
  c.classList.toggle("an");
  wunschSichern();
});
setTimeout(() => { try { wunschZahl(); } catch (e) {} }, 300);

// ================= Zuletzt angesehen =================
function zuletztListe() { try { return JSON.parse(localStorage.getItem("zuletzt-" + PROF) || "[]"); } catch (e) { return []; } }
function zuletztMerken(k) {
  const l = [k, ...zuletztListe().filter(x => x !== k)].slice(0, 12);
  try { localStorage.setItem("zuletzt-" + PROF, JSON.stringify(l)); } catch (e) {}
  zuletztZeigen();
}
function zuletztZeigen() {
  const box = document.getElementById("zuletzt");
  if (!box || !box.insertAdjacentHTML) return;
  const autos = zuletztListe().map(k => AUTOS.find(a => a.k === k)).filter(a => a && !AUSGEBLENDET[a.k]);
  const offen = box.querySelector && box.querySelector("details") ? box.querySelector("details").open : false;
  box.innerHTML = autos.length ? `<details class="zuletzt"${offen ? " open" : ""}><summary>🕘 Zuletzt angesehen (${autos.length})</summary>
    <div class="zuletzt-leiste">${autos.map(a => `<button type="button" class="zl-karte" data-empf-detail="${esc(a.k)}">
      ${a.img ? `<img loading="lazy" src="${esc(a.img)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : `<span class="wo-ohne">🚗</span>`}
      <span class="zl-preis">${a.p ? zahl(a.p) + " " + esc(a.w) : "Preis ?"}</span>
      <span class="zl-titel">${esc([a.j, a.va, a.km != null ? zahl(a.km) + " km" : ""].filter(Boolean).join(" · "))}</span>
      ${a.on ? "" : `<span class="zl-weg">nicht mehr online</span>`}</button>`).join("")}</div></details>` : "";
}

// ================= Z06-Paket als Knöpfe =================
function paketKnoepfe() {
  const w = document.getElementById("paket-wahl");
  if (!w || !w.querySelectorAll) return;
  w.querySelectorAll("[data-paket]").forEach(b => b.classList.toggle("an", b.dataset.paket === $("f-paket").value));
}
document.addEventListener("click", e => {
  const b = e.target.closest && e.target.closest("[data-paket]");
  if (!b) return;
  $("f-paket").value = b.dataset.paket;
  paketKnoepfe();
  zeigen();
});

// ================= Aktive Filter als Kästchen mit ✕ =================
function filterStandard(f) {
  return {"f-sort": "preis-auf", "f-status": "online", "f-pbasis": "e", "f-fotos": "mit", "f-paket": "ohne1"}[f] || "";
}
const FILTER_NAMEN = {"f-suche": "Suche", "f-pmax": "Preis bis", "f-pmin": "Preis ab", "f-kmmax": "km bis", "f-jvon": "Baujahr ab",
  "f-jbis": "Baujahr bis", "f-auktion": "Auktionen", "f-pbasis": "Preis", "f-deal": "Markt", "f-c5": "Modell", "f-umbau": "Umbauten",
  "f-dmax": "Entfernung bis", "f-status": "Anzeigen", "f-fotos": "Fotos", "f-smart": "Smart-Filter", "f-paket": "Paket", "f-punkte": "Punkte ab", "f-motor": "Motor", "f-fl": "Facelift",
  "f-fa-unbek": "Farbe unbekannt", "f-au-unbek": "ohne Beschreibung"};
function aktiveFilter() {
  const box = document.getElementById("aktive-filter");
  if (!box || !box.insertAdjacentHTML) return;
  const teile = [];
  FELDER.forEach(f => {
    if (f === "f-sort" || !$(f) || $(f).value === filterStandard(f) || $(f).value == null) return;
    const el = $(f);
    let wert = el.tagName === "SELECT" && el.options && el.selectedIndex >= 0 ? el.options[el.selectedIndex].text : el.value;
    if (/pmax|pmin/.test(f)) wert = zahl(+el.value) + " €"; else if (/kmmax|dmax/.test(f)) wert = zahl(+el.value) + " km";
    teile.push({art: "feld", id: f, text: `${FILTER_NAMEN[f] || f}: ${wert}`});
  });
  document.querySelectorAll("details.mw.aktiv").forEach(d => {
    const titel = d.parentElement && d.parentElement.querySelector(".mw-titel");
    const sum = d.querySelector("summary");
    teile.push({art: "mw", id: d.id, text: `${titel ? titel.childNodes[0].textContent.trim() : ""}: ${sum ? sum.textContent.trim() : ""}`});
  });
  const mehr = document.getElementById("mehr-filter");
  if (mehr) {
    const n = [...mehr.querySelectorAll("select, input, details.mw")].filter(x =>
      x.classList && x.classList.contains("mw") ? x.classList.contains("aktiv") : x.id && x.value !== filterStandard(x.id) && x.type !== "checkbox").length;
    const z = document.getElementById("mehr-zahl");
    if (z) z.textContent = n ? `(${n} aktiv)` : "";
  }
  box.innerHTML = teile.length ? `<span class="af-titel">Aktive Filter:</span>` + teile.map(x =>
    `<button type="button" class="af" data-af-art="${x.art}" data-af="${x.id}">${esc(x.text)} <b>✕</b></button>`).join("") +
    `<button type="button" class="af af-alle" data-af-art="alle">alle zurücksetzen</button>` : "";
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-af-art]");
  if (!b) return;
  const art = b.dataset.afArt, id = b.dataset.af;
  if (art === "alle") { $("f-reset").click(); return; }
  if (art === "feld") $(id).value = filterStandard(id);
  if (art === "mw") {
    const d = $(id);
    if (id === "zustand-box") d.querySelectorAll(".chip[data-z]").forEach(c => c.classList.add("an"));
    else d.querySelectorAll(".chip.an").forEach(c => c.classList.remove("an"));
    if (typeof landText === "function") landText();
    if (typeof quelleText === "function") quelleText();
  }
  zeigen();
});

// ---- Detailansicht: alle Fotos groß + alle Infos ----
let dFotos = [], dNr = 0, dAuto = null;
function detailOeffnen(a) {
  dAuto = a;
  setTimeout(() => { gesehenMerken(a.k); zuletztMerken(a.k); }, 0);
  dFotos = a.fo.slice();
  if (a.img && a.img.startsWith("daten/")) { if (dFotos.length) dFotos[0] = a.img; else dFotos = [a.img]; }
  if (a.fx) dFotos = [];
  $("d-info").innerHTML = karte(a, false);
  $("d-info").querySelectorAll("details").forEach(d => d.open = !d.classList.contains("checkliste"));
  $("d-daumen").innerHTML = dFotos.length > 1 ? dFotos.map((u, i) =>
    `<img loading="lazy" src="${esc(u)}" data-i="${i}" referrerpolicy="no-referrer" alt="Foto ${i + 1}" onerror="this.remove()">`).join("") : "";
  detailFoto(0);
  $("detail").classList.add("offen");
  $("detail").scrollTop = 0;
  document.body.style.overflow = "hidden";
  if (!history.state || !history.state.detail) history.pushState({detail: 1}, "");
}
function detailFoto(nr) {
  const g = $("d-gross");
  if (!dFotos.length) { g.innerHTML = dAuto.fx ? FOTO_SERVER_WEG : KEIN_FOTO; return; }
  dNr = (nr + dFotos.length) % dFotos.length;
  const pfeile = dFotos.length > 1 ? `<button id="d-zurueck" aria-label="Vorheriges Foto">‹</button><button id="d-vor" aria-label="Nächstes Foto">›</button>` : "";
  g.innerHTML = `<img src="${esc(dFotos[dNr])}" referrerpolicy="no-referrer" alt="${esc(dAuto.t)}"
     onerror="this.outerHTML='<div class=kein-foto>📷<br><small>Dieses Foto lädt nicht</small></div>'">${pfeile}` +
    `<span id="d-nr">${dNr + 1} / ${dFotos.length}</span>`;
  $("d-daumen").querySelectorAll("img").forEach(im => im.classList.toggle("an", +im.dataset.i === dNr));
  const aktiv = $("d-daumen").querySelector("img.an");
  if (aktiv) aktiv.scrollIntoView({block: "nearest", inline: "nearest"});
}
function detailZu(vonZurueck) {
  if (!$("detail").classList.contains("offen")) return;
  $("detail").classList.remove("offen");
  document.body.style.overflow = "";
  if (!vonZurueck && history.state && history.state.detail) history.back();
}
window.addEventListener("popstate", () => { $("galerie").classList.remove("offen"); detailZu(true); });
$("d-zu").onclick = () => detailZu();
$("detail").addEventListener("click", e => {
  if (e.target.id === "detail") return detailZu();
  if (e.target.id === "d-vor") return detailFoto(dNr + 1);
  if (e.target.id === "d-zurueck") return detailFoto(dNr - 1);
  const d = e.target.closest(".d-daumen img"); if (d) return detailFoto(+d.dataset.i);
  if (e.target.closest(".d-gross img")) { gFotos = dFotos; $("galerie").classList.add("offen"); galerie(dNr); }
});
let dWisch = null;
$("d-gross").addEventListener("touchstart", e => dWisch = e.touches[0].clientX, {passive: true});
$("d-gross").addEventListener("touchend", e => {
  if (dWisch == null) return;
  const d = e.changedTouches[0].clientX - dWisch;
  if (Math.abs(d) > 40) detailFoto(dNr + (d < 0 ? 1 : -1));
  dWisch = null;
});
$("g-vor").onclick = () => galerie(gNr + 1);
$("g-zurueck").onclick = () => galerie(gNr - 1);
$("g-zu").onclick = () => $("galerie").classList.remove("offen");
$("galerie").addEventListener("click", e => { if (e.target.id === "galerie") $("galerie").classList.remove("offen"); });
document.addEventListener("keydown", e => {
  if (!$("galerie").classList.contains("offen")) {
    if (!$("detail").classList.contains("offen") || /TEXTAREA|INPUT/.test(e.target.tagName)) return;
    if (e.key === "ArrowRight") detailFoto(dNr + 1);
    if (e.key === "ArrowLeft") detailFoto(dNr - 1);
    if (e.key === "Escape") detailZu();
    return;
  }
  if (e.key === "ArrowRight") galerie(gNr + 1);
  if (e.key === "ArrowLeft") galerie(gNr - 1);
  if (e.key === "Escape") $("galerie").classList.remove("offen");
});
let wischStart = null;
$("galerie").addEventListener("touchstart", e => wischStart = e.touches[0].clientX, {passive: true});
$("galerie").addEventListener("touchend", e => {
  if (wischStart == null) return;
  const d = e.changedTouches[0].clientX - wischStart;
  if (Math.abs(d) > 40) galerie(gNr + (d < 0 ? 1 : -1));
  wischStart = null;
});

// ---- Bedienung ----
FELDER.forEach(f => $(f).addEventListener(["f-suche", "f-pmax", "f-kmmax", "f-dmax"].includes(f) ? "input" : "change", zeigen));
// Dropdowns mit Häkchen: anhaken, Schnellknöpfe, "Fertig", nur eins gleichzeitig offen, Klick daneben schließt
document.addEventListener("click", e => {
  const offen = e.target.closest("details.mw");
  document.querySelectorAll("details.mw[open]").forEach(d => { if (d !== offen) d.open = false; });
  if (!offen) return;
  if (e.target.closest(".mw-fertig")) { offen.open = false; return; }
  const c = e.target.closest(".mw-liste .chip");
  const z = e.target.closest("[data-zgruppe]");
  if (c) c.classList.toggle("an");
  else if (z) document.querySelectorAll(".chip[data-z]").forEach(x => x.classList.toggle("an",
    z.dataset.zgruppe === "alle" || !/schaden|salvage|defekt|bastler|unfall|hagel|flut|brand/i.test(x.dataset.z)));
  else return;
  landText(); quelleText(); zeigen();
});
document.addEventListener("keydown", e => { if (e.key === "Escape") document.querySelectorAll("details.mw[open]").forEach(d => d.open = false); });
$("f-reset").onclick = () => {
  FELDER.forEach(f => $(f).value = filterStandard(f));
  document.querySelectorAll(".chip[data-z]").forEach(c => c.classList.add("an"));
  document.querySelectorAll(".chip[data-a]").forEach(c => c.classList.remove("an"));
  document.querySelectorAll(".chip[data-l]").forEach(c => c.classList.remove("an"));
  document.querySelectorAll(".chip[data-qn]").forEach(c => c.classList.remove("an"));
  document.querySelectorAll(".chip[data-v], .chip[data-fa], .chip[data-ge], .chip[data-ak]").forEach(c => c.classList.remove("an"));
  landText();
  quelleText();
  zeigen();
};
$("quelle-box").addEventListener("click", e => {
  const s = e.target.closest("[data-qgruppe]");
  if (s) {
    const gr = s.dataset.qgruppe;
    document.querySelectorAll(".chip[data-qn]").forEach(x => x.classList.toggle("an",
      gr === "ohne-auktion" ? !IST_UNFALLAUKTION(x.dataset.qn) : gr === "nur-auktion" ? IST_AUKTION(x.dataset.qn) : false));
  } else return;
  quelleText();
  zeigen();
});
const NORDAMERIKA = ["USA", "Kanada"];
$("land-box").addEventListener("click", e => {
  const s = e.target.closest("[data-gruppe]");
  if (s) {
    const gr = s.dataset.gruppe;
    document.querySelectorAll(".chip[data-l]").forEach(x => x.classList.toggle("an",
      gr === "europa" ? !NORDAMERIKA.includes(x.dataset.l) && !["Japan", "Australien", "Neuseeland", "?"].includes(x.dataset.l)
      : gr === "nordamerika" ? NORDAMERIKA.includes(x.dataset.l)
      : gr === "de" ? x.dataset.l === "Deutschland" : false));
  } else return;
  landText();
  zeigen();
});

function filterOffen(an) {
  $("filter").classList.toggle("zu", !an);
  document.documentElement.classList.toggle("filter-offen", an && innerWidth <= 700);
  $("filter-knopf").textContent = an ? (innerWidth <= 700 ? "✕ Filter schließen" : "✕ Weniger Filter") : (innerWidth <= 700 ? "⚙️ Filter & Sortierung" : "⚙️ Alle Filter");
}
$("filter-knopf").onclick = () => filterOffen($("filter").classList.contains("zu"));
filterOffen(false);
$("filter-fertig").onclick = () => { filterOffen(false); $("info").scrollIntoView({behavior: "smooth", block: "start"}); };
// Knopf "⬆ Filter" erscheint, sobald die Filter aus dem Bild gescrollt sind
if (typeof window !== "undefined" && window.addEventListener) {
  window.addEventListener("scroll", () => {
    const unten = $("filter").getBoundingClientRect().bottom;
    $("nach-oben").classList.toggle("sichtbar", unten < 0);
  }, {passive: true});
}
$("nach-oben").onclick = () => {
  filterOffen(true);
  if (innerWidth > 700) $("filter").scrollIntoView({behavior: "smooth"});
};
[$("liste"), $("d-info")].forEach(el => el.addEventListener("input", e => {
  const n = e.target.closest(".notiz");
  if (n && MERK[n.dataset.k]) { MERK[n.dataset.k].n = n.value; merkSichern(); }
}));
$("merk-speichern").onclick = () => {
  // Datei in den Download-Ordner legen – der PC liest sie beim nächsten Suchlauf
  const blob = new Blob([JSON.stringify(MERK, null, 1)], {type: "application/json"});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob); link.download = "corvette_merkliste.json";
  document.body.appendChild(link); link.click(); link.remove();
};
merkSichern();

// ---- Marktpreise ----
(function () {
  const z = v => v == null ? "–" : zahl(v);
  const zeilen = MARKT.jahre.map(j => `<tr><td>${j.j}</td><td>${z(j.eu)} <small>(${j.eun})</small></td>` +
    `<td>${z(j.us_kauf)}</td><td>${z(j.us)} <small>(${j.usn})</small></td><td>${z(j.km)}</td></tr>`).join("");
  const wochen = MARKT.wochen.length > 1 ? `<p><b>Entwicklung</b> (Median fertig in DE, Autos ohne Schaden)</p><table>
    <tr><th>Stand</th><th>Angebote</th><th>Europa</th><th>USA/Kanada</th></tr>` +
    MARKT.wochen.map(w => `<tr><td>${datum(w.datum)}</td><td>${w.n}</td><td>${z(w.eu)} €</td><td>${z(w.us)} €</td></tr>`).join("") +
    `</table>` : `<p class="klein">Die Preisentwicklung erscheint hier, sobald das Programm ein paar Wochen Daten gesammelt hat.</p>`;
  $("markt").innerHTML = `<summary>📊 Marktpreise: Was kostet eine ${KURZ} gerade? (Median, ohne Unfallwagen und Auktionen)</summary>
    <table><tr><th>Baujahr</th><th>Europa (Anzahl)</th><th>USA Kaufpreis</th><th>USA fertig in DE (Anzahl)</th><th>typische km</th></tr>${zeilen}</table>
    <p class="klein">„Fertig in DE“ = Kaufpreis + Transport + Zoll + Einfuhrumsatzsteuer + Umbau/TÜV (Schätzung, Werte in einstellungen.py).
    Median = der mittlere Preis: Die Hälfte der Autos ist billiger, die Hälfte teurer.</p>${wochen}`;
})();
laden();
// Einmalig: Z06-Paket auf „Kein 1LZ“ umstellen (neuer Standard), danach gilt die eigene Wahl
try { if (!localStorage.getItem("paket-v2")) { $("f-paket").value = "ohne1"; localStorage.setItem("paket-v2", "1"); } } catch (e) {}
paketKnoepfe();
zuletztZeigen();
zeigen();
if (GETEILT) {
  try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
  setTimeout(() => {
    const a = AUTOS.find(x => x.k === GETEILT);
    if (a) { detailOeffnen(a); if (!a.on) meldung("Dieses Auto ist nicht mehr online"); }
    else meldung("Dieses Auto gibt es auf der Seite nicht mehr");
  }, 300);
}

// ---- Automatisch aktualisieren ----
// Der PC sucht im Hintergrund regelmäßig neu. Ist diese Seite offen, lädt sie sich alle
// 5 Minuten neu – aber nur, wenn du 2 Minuten lang nichts angeklickt oder gescrollt hast.
// Filter und Scroll-Position bleiben dabei erhalten.
if (typeof window !== "undefined" && window.addEventListener) {
  let letzteAktion = Date.now();
  ["scroll", "click", "keydown", "touchstart", "input"].forEach(ev =>
    window.addEventListener(ev, () => { letzteAktion = Date.now(); }, { passive: true }));
  setInterval(() => {
    if (Date.now() - letzteAktion > 120000) {
      try { sessionStorage.setItem("c5-scroll", String(window.scrollY)); } catch (e) {}
      location.reload();
    }
  }, 300000);
  try {
    const y = sessionStorage.getItem("c5-scroll");
    if (y) { sessionStorage.removeItem("c5-scroll"); setTimeout(() => window.scrollTo(0, +y), 50); }
  } catch (e) {}
}
__KI_BERATER__
__ABGLEICH__
</script>
</body>
</html>
"""
