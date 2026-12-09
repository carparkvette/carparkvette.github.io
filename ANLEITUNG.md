# Corvette-Sucher – Anleitung

(Die meisten Abschnitte beschreiben die C5-Suche. Zur C7 Z06 siehe „Mehrere Suchen“ weiter unten.)

Sammelt **alle** Corvette-C5-Angebote (US-Modelljahr 1997–2004) von vielen Auto-Seiten
und Auktionen in einer Datenbank. Eine Übersichtsseite zeigt sie mit Fotos.
Dazu gehören jeder Preis und jeder Zustand, also auch Unfallwagen und Totalschäden.

## Benutzen

1. **Doppelklick auf `START.bat`.**
   Ein schwarzes Fenster zeigt den Fortschritt. Am Ende öffnet sich die Übersicht
   im Browser.
2. Die Übersicht ist die Datei **`corvette_angebote.html`**. Du kannst sie jederzeit
   per Doppelklick öffnen, auch ohne Internet.
3. Starte `START.bat` so oft du willst, z. B. einmal täglich. Bei jedem Lauf
   - kommen neue Autos dazu (sie tragen 3 Tage lang die Marke **NEU**),
   - werden Preisänderungen gemerkt (Marke **Preis gesenkt**),
   - werden verschwundene Inserate als **nicht mehr online** markiert. Sie werden nicht gelöscht.

Ein kompletter Lauf dauert etwa **1 Stunde**. Die langsamsten Seiten sind
uscar-trader (rund 30 Minuten), ClassicCars.com, OLX.bg und Kleinanzeigen.
Der allererste Lauf dauert länger, weil er alle Fotos herunterlädt.
Der Computer muss dabei an bleiben, sonst nichts.

## Die Übersichtsseite

- **Filter**: Suche, Land, Quelle (Webseite), Entfernung bis (km), Baujahr von/bis,
  Höchstpreis (€), max. km, Variante (Coupé/Cabrio/Hardtop/Z06), Status
  (online/nicht mehr online), Zustand und „nur sichere C5“.
  Auf dem Handy öffnest du die Filter über den Knopf „Filter & Sortierung“.
- **Weitere Filter** (unten im Filterbereich, wie bei mobile.de):
  Preis ab, **Farbe**, **Getriebe** (Schalter/Automatik), **Angebotsart**
  (Festpreis/Verhandlungsbasis/Auktion) und **Ausstattung** zum Anklicken. Bei der Ausstattung
  musst du alles Gewählte erfüllen: **Z51-Paket**, Head-up-Display, Commemorative Edition,
  50th Anniversary, Pace Car, Magnetic Ride, Kompressor/Turbo, Umbau/Tuning, Originalzustand.
  Farbe, Getriebe und Ausstattung erkennt das Programm aus den Angaben und dem Text
  des Inserats. Steht dort nichts, landet das Auto unter „unbekannt“.
  Die Zahl hinter jedem Eintrag sagt, wie viele Autos es gibt.
- **Sortierung**: Preis, Baujahr, Kilometer, **Entfernung (nächstes zuerst)**, neueste Funde.
- **Entfernung**: Luftlinie bis zu deinem Wohnort (oben auf der Seite einstellbar). Die Straße ist meist 20–30 % länger.
- **Dasselbe Auto auf mehreren Seiten**: Es erscheint als **eine** Karte mit **Reitern**
  oben. Jeder Reiter ist ein Angebot und zeigt Land, Preis in €, Seite und Entfernung.
  Markiert sind „💶 günstigstes“ und „📍 am nächsten“.
  - „Dasselbe Auto (gleiche VIN)“: sicher, weil die Fahrgestellnummer gleich ist.
  - „Vermutlich dasselbe Auto“: gleiches Baujahr, fast gleicher km-Stand und ähnlicher Preis
    auf verschiedenen Seiten. Bitte selbst vergleichen.
- **Marke „vermutlich C5“**: Das Inserat nennt kein Modelljahr. Das Programm hat die C5
  z. B. an der Erstzulassung 1997–2004 oder an 5,7 l und unter 395 PS erkannt.
  Den Grund findest du unter „Details“.
- **Foto anklicken**: Galerie mit allen Fotos (Pfeiltasten oder wischen).
- **Details**: Beschreibung, VIN, Erstzulassung, Begründung der Einstufung, Preisverlauf.
- **„Weitere Seiten zum selbst Nachschauen“** (oben aufklappen): Links zu Seiten, die
  Programme sperren (siehe unten).
- Deine Filter-Einstellungen werden gemerkt.

### Was bedeutet „Zustand“?

Bei Auktionen (IAAI, Copart) meldet die Seite den Schaden selbst. Bei allen anderen
Seiten liest das Programm Titel und Beschreibung nach Stichwörtern in vielen
Sprachen durch:

| Zustand | erkannt an z. B. |
|---|---|
| Totalschaden / Salvage | salvage, rebuilt title, flood, total loss, Totalschaden, Salvage-Papiere |
| Unfall / Schaden | damage, wreck, accident, hail, Unfallwagen, schade, szkoda, sérült |
| Defekt / Bastlerfahrzeug | not running, project car, Motorschaden, defekt |
| Gebraucht – Clean Title | Die Seite meldet ausdrücklich „Clean Title“ |
| Gebraucht | keine Hinweise gefunden |

Wörter wie „No accidents“ oder „unfallfrei“ zählen **nicht** als Unfall.
Die Einstufung ist nur eine Schätzung. Prüfe immer das Originalinserat und am besten
einen Historienbericht (Carfax/AutoCheck).

### Auktionen (IAAI, Copart, Bring a Trailer)

Der Preis ist hier das **aktuelle Gebot** oder der „Sofort kaufen“-Preis, sofern vorhanden.
Ohne Gebot steht „noch kein Gebot“. Bei IAAI und Copart bieten oft nur registrierte
Käufer. Privatleute aus Deutschland kaufen dort meist über einen **Broker** oder
Importdienst. Die Auktionsgebühren kommen zum Preis hinzu.

## Webseiten

| Seite | Land | Was |
|---|---|---|
| uscar-trader.com | USA/Kanada | Händlerangebote |
| IAAI | USA/Kanada | Auktionen für Unfall- und Versicherungsautos |
| Copart | USA + Kanada | Auktionen für Unfall- und Versicherungsautos |
| Bring a Trailer | USA | Online-Auktionen (nur laufende) |
| ClassicCars.com | USA | Börse für Liebhaberfahrzeuge (langsam, ca. 12 Minuten) |
| AutoScout24.de | DE, AT, BE, ES, FR, IT, LU, NL | inkl. Unfallwagen |
| mobile.de | DE | über die E-Mails deines mobile.de-Suchauftrags (siehe „mobile.de einrichten“) |
| Kleinanzeigen.de | DE | inkl. Unfallwagen |
| eBay.de + eBay Motors | DE/USA | **nur mit eigenem Schlüssel**, siehe unten |
| willhaben.at | AT | |
| Marktplaats.nl / 2dehands.be | NL / BE | |
| Gaspedaal.nl | NL | sammelt über 40 niederländische Seiten (AutoTrack, ANWB, Händler …) |
| Blocket / Finn / DBA | SE / NO / DK | |
| Bytbil | SE | schwedische Händlerbörse |
| Otomoto | PL | |
| Sauto.cz, Bazoš.cz, Bazoš.sk | CZ / SK | |
| Hasznaltauto.hu | HU | sperrt manchmal nach Seite 1; dann wird nur gespeichert, was gelesen wurde |
| OLX.ro / OLX.bg | RO / BG | sehr langsam |
| Autovit.ro | RO | gleiche Firma wie Otomoto |
| Mobile.bg | BG | Importautos, die noch in Kanada/USA stehen, zeigen dieses Land |
| Autobazar.eu | SK (+ CZ) | |
| Polovni Automobili | RS (Serbien) | |
| ss.com | LV (Lettland) | größte Kleinanzeigen-Seite im Baltikum |

Gibt eine Seite einmal einen Fehler, wird nur diese Seite übersprungen. Ihre Autos
werden dann **nicht** als „nicht mehr online“ markiert.

### Nicht automatisch durchsuchbar

Diese Seiten sperren Programme ausdrücklich (Captcha/Bot-Schutz). Solche Sperren
umgeht das Programm bewusst **nicht**: mobile.de (dafür gibt es den E-Mail-Weg, siehe unten), AutoScout24.ch, tutti.ch, leboncoin,
La Centrale, Subito.it, Nettiauto, Bilbasen, Copart UK/DE, Cars.com, CarGurus,
Autotrader.com, Cars & Bids, CorvetteForum, Facebook Marketplace, AutoUncle, Auto24.lv,
Njuškalo (Kroatien) und Bolha (Slowenien). AutoTempest lädt seine Treffer nur über eine
geschützte Schnittstelle nach; es zeigt außerdem dieselben Autos wie Cars.com, Autotrader & Co.
Autorola, AutoOnline und BCA sind **nur für Händler**.

Ebenfalls nicht automatisch lesbar: Hemmings, Car & Classic, Mecum, Barrett-Jackson,
IAAI Kanada, Impact Auto Auctions, Copart Spanien, SYNETIQ, Collecting Cars, Catawiki,
Vavato, Troostwijk, Salvage Reseller, SCA, Klaravik und Bruun Rasmussen. Die Gründe: Sperren, Inhalte nur per
JavaScript, oder es sind ohnehin dieselben Autos wie bei Copart/IAAI.

👉 Für alle diese Seiten gibt es oben in der Übersicht fertige Links unter
„Weitere Seiten, Auktionen, Makler & Preisarchive“. Dort stehen außerdem:
- **Makler** (AutoBidMaster, A Better Bid, SalvageBid): Über sie kannst du als
  Privatperson ohne Händlerlizenz bei Copart und IAAI mitbieten. Es sind dieselben Autos,
  die das Programm schon von Copart/IAAI anzeigt.
- **Preisarchive** (bid.cars, Stat.vin, AutoAstat, Bring a Trailer): Dort siehst du, was
  eine C5 bei Auktionen **wirklich** gebracht hat. Das ist ideal, um Preise einzuschätzen.
**Spartipp:** Lege dort einen kostenlosen **E-Mail-Suchauftrag** an (z. B. bei
mobile.de: suchen, dann „Suche speichern“). Dann bekommst du neue C5 automatisch per E-Mail.

## Preise richtig vergleichen

**🚢 Import-Rechner:** Bei Autos von außerhalb der EU (USA, Kanada, Schweiz, Norwegen, GB …)
steht unter dem Preis „≈ X € fertig in Deutschland“. Ein Klick darauf zeigt die einzelnen Posten:
Kaufpreis, Auktionsgebühr, Transport, 10 % Zoll, 19 % Einfuhrumsatzsteuer, Umbau und TÜV.
Das sind **Schätzungen**. Die Werte kannst du in `corvette\einstellungen.py` anpassen. Hol dir vor dem
Kauf immer ein echtes Angebot von einer Spedition. Reparaturen bei Unfallwagen sind nicht eingerechnet.
- Sortierung **„Preis fertig in DE“**: Hier stehen US-Autos und deutsche Autos fair nebeneinander.
- **„Preisfilter gilt für“**: Hier stellst du ein, ob „Preis bis“ den Kaufpreis oder den Endpreis meint.

**💰 Schnäppchen-Erkennung:** Jedes Auto wird mit ähnlichen Autos verglichen: Baujahr ±1,
ähnliche km, gleicher Zustand, Z06 nur mit Z06. Verglichen wird immer der Preis fertig in Deutschland.
- „💰 25 % unter Marktpreis“ = deutlich billiger als vergleichbare Autos.
- Filter **„Marktvergleich: nur Schnäppchen“** und Sortierung **„Schnäppchen zuerst“**.
- Auktionen werden nicht bewertet, weil das aktuelle Gebot noch nicht der Endpreis ist.
- Ein sehr billiges Auto ist ein Grund, **genauer hinzuschauen**, keine Garantie. Oft hat es sehr
  viele km, eine schlechte Vorgeschichte oder steckt ein Fehler im Inserat dahinter.

**📊 Marktpreise:** Oben in der Übersicht steht eine Tabelle mit dem mittleren Preis pro
Baujahr: Europa gegen USA (Kaufpreis und fertig in DE). Mit der Zeit kommt auch die
Preisentwicklung Woche für Woche dazu.

**🔧 VIN-Check:** Bei Autos mit Fahrgestellnummer fragt das Programm die US-Behörde NHTSA:
Modelljahr, Motor (LS1/LS6), Karosserie, Werk. Passt das nicht zum Inserat, steht dort
„⚠ VIN prüfen“. Unter „Details“ stehen außerdem die **Rückrufe** für das Modelljahr, z. B. die bekannte
Lenkradschloss-Elektronik (ECL) der C5. Frag beim Kauf nach, ob sie erledigt sind.

**⭐ Merkliste:** Klicke auf den Stern oben rechts im Foto. Das Auto bekommt ein Notizfeld
(z. B. „Verkäufer angerufen, Rost hinten links“) und zeigt, wie sich der Preis seit dem Merken
geändert hat. Unter „Status“ zeigt **„⭐ Nur Merkliste“** nur deine gemerkten Autos.
Klicke danach oben auf **„💾 Merkliste für Meldungen speichern“**. Die Datei landet im
Download-Ordner. Ab dann meldet der PC gemerkte Autos **immer**, wenn sie billiger werden oder
verschwinden.

**📱 Aufs Handy:** Nach jedem Lauf legt das Programm die Übersicht zusätzlich in
`OneDrive\Corvette\corvette_angebote.html`. Damit sie auf dem Handy ankommt, musst du am PC bei
OneDrive angemeldet sein (Microsoft-Konto) und auf dem Handy die OneDrive-App haben. Dort öffnest du
die Datei, sie zeigt dann die Fotos aus dem Internet.

## Automatisch suchen und benachrichtigen

Der PC sucht von selbst. Dafür gibt es zwei Aufgaben in der **Windows-Aufgabenplanung**:
- **„Corvette C5 - schnelle Seiten (alle 30 Min)“**: Kleinanzeigen, AutoScout24, Otomoto,
  Blocket, Bytbil, Mobile.bg & Co. Ein neues Auto siehst du spätestens nach etwa 30 Minuten.
- **„Corvette C5 - alle Seiten (taeglich 3 Uhr)“**: zusätzlich USA, Copart, IAAI und
  ClassicCars. War der PC um 3 Uhr aus, läuft die Suche nach dem Einschalten.

Der PC muss an sein und du musst angemeldet sein. Gesperrter Bildschirm ist okay.
Während der Suche geht kein Fenster auf. Das Protokoll steht in
`daten\automatik_schnell.log` bzw. `daten\automatik_alles.log`.

**Bei einem neuen C5 oder einer Preissenkung** bekommst du:
- **eine** gesammelte **Windows-Meldung** pro Suchlauf (also höchstens alle 30 Minuten), z. B.
  „🏎️ 2 neue C5 + 1 billiger“. Ein Klick darauf öffnet die Übersicht.
- eine **E-Mail** mit Foto, Preis, km, Land, Entfernung und Link. Das funktioniert erst, wenn das App-Passwort
  eingetragen ist (siehe unten).

Beim allerersten Durchsuchen einer neuen Seite wird nichts gemeldet, sonst kämen hunderte Meldungen.

**Nur bestimmte Autos melden:** Öffne `corvette\einstellungen.py` mit dem Editor und ändere zum Beispiel
`MELDEN_MAX_PREIS_EUR = 30000` (nur bis 30.000 €) oder `MELDEN_MAX_ENTFERNUNG_KM = 1500`
(nur Europa) oder `MELDEN_LAENDER = ["Deutschland", "Polen"]`.

**Übersicht aktualisiert sich selbst:** Ist `corvette_angebote.html` im Browser offen, lädt sie
sich alle 5 Minuten neu. Das passiert nur, wenn du 2 Minuten lang nichts angeklickt hast. Deine Filter
bleiben erhalten.

**Automatik ausschalten:** Windows-Taste, „Aufgabenplanung“ öffnen, links
„Aufgabenplanungsbibliothek“ wählen, die Corvette-Aufgabe rechts anklicken und „Deaktivieren“ wählen.

## E-Mail einrichten (einmalig, ca. 5 Minuten)

Google erlaubt Programmen das Senden nur mit einem **App-Passwort**. Das ist ein
Extra-Passwort nur für dieses Programm. Dein normales Passwort bleibt geheim.

1. Öffne **myaccount.google.com/security** und melde dich an.
2. Schalte **„Bestätigung in zwei Schritten“** ein, falls sie noch aus ist. Ohne sie gibt es
   keine App-Passwörter.
3. Öffne **myaccount.google.com/apppasswords**.
4. Gib als Namen z. B. `Corvette-Sucher` ein und klicke auf **„Erstellen“**.
5. Google zeigt ein Passwort aus **16 Buchstaben** (z. B. `abcd efgh ijkl mnop`). Kopiere es.
6. Öffne `C:\Corvette\mail_zugang.txt` mit dem Editor. Ersetze bei `App-Passwort=` die `...`
   durch das kopierte Passwort und speichere die Datei.

Ab dem nächsten Suchlauf kommen die E-Mails. Die Mail kommt von dir an dich selbst.
Wenn du das App-Passwort auf derselben Google-Seite löschst, ist der Zugang sofort gesperrt.

## mobile.de einrichten (einmalig, kostenlos, ca. 5 Minuten)

mobile.de sperrt Programme komplett. Erlaubt ist aber der **Suchauftrag**: mobile.de
schickt dir neue Inserate per E-Mail. Das Programm liest diese E-Mails aus deinem Gmail-Postfach.
Es liest nur, löscht nichts und verändert nichts. So landen die mobile.de-Autos ganz normal in der
Übersicht und in den Meldungen.

Voraussetzung: Das **Gmail-App-Passwort** ist in `mail_zugang.txt` eingetragen (siehe „E-Mail einrichten“).

1. Öffne **mobile.de** und lege ein kostenloses Konto mit deiner Gmail-Adresse an
   („Anmelden“ → „Registrieren“).
2. Suche: Marke **Chevrolet**, Modell **Corvette**. Bei Erstzulassung **von 1997**, aber das
   „bis“ **leer** lassen oder auf 2012 setzen. Viele C5-Importe wurden erst später zugelassen.
   Aussortieren tut das Programm selbst. Wenn möglich auch „beschädigte Fahrzeuge anzeigen“ wählen.
3. Klicke auf **„Suche speichern“** und schalte die **E-Mail-Benachrichtigung** ein, so häufig wie
   möglich (z. B. „sofort“).
4. Fertig. Ab der ersten mobile.de-E-Mail erscheinen die Autos in der Übersicht unter der Quelle
   „mobile.de (E-Mail-Suchauftrag)“. Lass die E-Mails im **Posteingang**, das Programm schaut dort nach.

Gut zu wissen:
- mobile.de schickt nur **neue** Inserate ab dem Tag, an dem du den Suchauftrag anlegst. Für
  ältere Inserate gibt es weiter den Link „mobile.de“ in der Übersicht.
- Kommt ein Auto 30 Tage lang in keiner E-Mail mehr vor, gilt es als „nicht mehr online“.
  Ob es wirklich weg ist, siehst du per Klick auf das Inserat.
- Das funktioniert genauso mit Suchaufträgen anderer Seiten. Sag Bescheid, wenn du das z. B. für
  AutoScout24.ch oder leboncoin willst.

## Ausstattung, Mängel und Reparaturen aus dem Inseratstext

Das Programm öffnet jedes Inserat einmal und liest den Beschreibungstext. Es arbeitet langsam,
damit keine Seite überlastet wird: bei jedem 30-Minuten-Lauf bis zu 4 Minuten, nachts bis zu 45 Minuten.
Aus dem Text erkennt es in vielen Sprachen:
- ✅ **Ausstattung** (HUD, Leder, Bose, Targa, Z51, Magnetic Ride …)
- ⚠️ **Mängel** (Rost, Ölverlust, Warnleuchten, Kratzer, „funktioniert nicht“ …)
- 🔧 **Repariert/erneuert** (Reifen, Bremsen, Kupplung, Lenkradschloss …)
- ⚙️ **Umbauten** (Nockenwelle, Krümmer, Kompressor, Sportauspuff …)
- 👍 **Pluspunkte** (unfallfrei, Scheckheft, 1. Hand, Garagenwagen …)

Bei jedem Punkt steht der Originalsatz aus dem Inserat. Zu sehen ist alles per Klick aufs Foto
(Detailansicht). Auf der Karte steht eine Kurzfassung, z. B. „⚠️ 2 Mängel · 🔧 4 erneuert“.
Die Erkennung arbeitet mit Stichwörtern. Sie ist eine Hilfe, kein Gutachten, darum vor dem Kauf immer selbst lesen.

## An Freunde oder Kollegen weitergeben

Doppelklick auf **`weitergeben.bat`**. Auf deinem Schreibtisch erscheint eine ZIP-Datei
(ca. 1 MB) mit dem Programm und allen bisher gefundenen Autos. Deine Passwörter (`mail_zugang.txt`,
`ebay_zugang.txt`) sind **nicht** dabei. Der Empfänger:
1. entpackt die ZIP an einen festen Platz, z. B. `C:\Corvette-C5-Sucher`,
2. doppelklickt `einrichten.bat`, wählt, **welche Autos** gesucht werden, und gibt seine Postleitzahl ein.

## Mehrere Suchen: C5 und C7 Z06

Das Programm sucht mehrere Autos gleichzeitig. Ganz oben in der Übersicht gibt es dafür **Reiter**
(„Corvette C5“, „C7 Z06“). Jede Suche hat eigene Filter. Welche Suchen laufen, steht in
`corvette\einstellungen.py` unter `AKTIVE_PROFILE`.

**C7 Z06 (Modelljahr 2015–2019)**, dabei gilt:
- Es wird nur eine echte Z06 aufgenommen (LT4-Kompressormotor, 650 PS). Stingray und Grand Sport
  mit „Z06-Optik“ fliegen raus, ebenso die neue C8 Z06 ab 2023. Bei US-Autos prüft die
  Fahrgestellnummer das sicher (8. Stelle „6“ = LT4).
- **Totalschäden werden gar nicht aufgenommen.** Copart und IAAI werden für die Z06 nicht durchsucht.
- **Paket-Filter**: alle / ohne kahle 1LZ / nur 2LZ+3LZ / nur 3LZ. „laut VIN ✔“ heißt: Das Paket
  kommt aus der Fahrgestellnummer und stimmt sicher. Sonst stammt es aus dem Inseratstext.
- **Ausstattungs-Knöpfe**: Z07, Carbon-Keramik-Bremsen, Competition-Sitze, Carbon-Aero, Carbon-Dach,
  Front-Lift, Performance Data Recorder usw. Ist mehreres angeklickt, wird nur gezeigt, was alles davon hat.
- **Ausstattungs-Punkte**: 3LZ 3, 2LZ 1, Z07 3, Keramik 2, Comp-Sitze 2, Rest je 1. Die Sortierung
  „Ausstattung: beste zuerst“ zeigt die vollsten Autos oben.

Das Einrichtungsprogramm installiert Python, falls es fehlt, und richtet die automatische Suche ein. Danach
läuft alles bei ihm unabhängig von deinem PC, mit eigener Entfernung und eigenen Meldungen.

## eBay einrichten (einmalig, kostenlos, ca. 10 Minuten)

eBay sperrt normale Abrufe, bietet aber eine **offizielle, erlaubte Schnittstelle** an:

1. Gehe auf **developer.ebay.com** und klicke auf „Register“. Melde dich mit
   deinem eBay-Konto an oder lege ein neues an.
2. Nach der Bestätigung (kann 1 Tag dauern) öffne „My Account“ → **„Application Keys“**.
3. Gib einen Namen für die Anwendung ein (z. B. „corvette-suche“) und erzeuge die Schlüssel für
   **Production** (nicht „Sandbox“).
4. Kopiere **App ID (Client ID)** und **Cert ID (Client Secret)**.
5. Öffne im Ordner `C:\Corvette` die Datei **`ebay_zugang.txt`** mit dem Editor und
   ersetze die `...`:
   ```
   App-ID=DeinName-corvette-PRD-1234567890-abcdef12
   Cert-ID=PRD-1234567890ab-cdef-1234-5678-90ab
   ```
   Speichern, fertig. Ab dem nächsten Lauf ist eBay dabei.
   Die Cert-ID ist wie ein Passwort. Gib sie nicht weiter.

## Was wird gespeichert?

Alles liegt im Ordner `daten`:
- `corvette.db` ist die Datenbank. Sie enthält Foto-Links, Preis, km, Baujahr, Zustand, Standort,
  Link, Fund-Datum, zuletzt gesehen, online/offline und den Preisverlauf.
- `fotos\` enthält das Hauptfoto jedes Autos. Es bleibt auch, wenn das Inserat verschwindet.

**Sicherung:** Kopiere einfach den Ordner `daten` woanders hin.

## Wichtig: C5 = Modelljahr, nicht Erstzulassung

Gesucht wird nach dem **US-Modelljahr 1997–2004**, nicht nach der Erstzulassung. Viele
Importe wurden in Europa erst später zugelassen und sind trotzdem dabei.
Das Modelljahr steht auch in der Fahrgestellnummer (VIN, 10. Stelle: V=1997, W=1998,
X=1999, Y=2000, 1=2001, 2=2002, 3=2003, 4=2004).

## Weitere Befehle

Im Ordner `C:\Corvette` in PowerShell:
- `python main.py --nur-bericht`: nur die Übersicht neu erzeugen (ohne Internet)
- `python main.py --nicht-oeffnen`: Browser am Ende nicht öffnen
- `python main.py --schnell`: nur die schnellen Seiten durchsuchen (das macht die Automatik alle 30 Minuten)
- `python main.py --nur iaai,copart`: nur bestimmte Seiten durchsuchen
  (Kürzel: uscartrader, iaai, copart, copart_ca, bringatrailer, classiccars, autoscout24, kleinanzeigen, ebay,
  willhaben, marktplaats, zweitehands, blocket, finn, dba, otomoto, sauto, bazos_cz,
  bazos_sk, hasznaltauto, olx_ro, olx_bg, gaspedaal, bytbil, autovit, mobilebg, autobazar,
  polovni, sscom, mobilede)

## Eine neue Webseite hinzufügen (für später)

1. Neue Datei in `corvette\seiten\` anlegen (Vorlage: `willhaben.py`).
2. In `corvette\seiten\__init__.py` importieren und in die Liste `SEITEN` eintragen.

## Einstellungen

In `corvette\einstellungen.py` stehen z. B. dein Standort für die Entfernung, die Pause
zwischen Abrufen und die Ersatz-Wechselkurse. Normalerweise holt das Programm die
aktuellen Kurse der Europäischen Zentralbank.
