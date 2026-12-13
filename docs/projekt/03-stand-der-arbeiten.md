# Stand der Arbeiten / Projektgedächtnis

Dieses Dokument hält fest, was entschieden wurde, wo das Projekt steht und was als Nächstes kommt.
Neueste Einträge oben.

## Aktueller Stand

**Umgesetzt** (Details im Verlauf unten)
- Technische Basis: Auth, MFA (PIN/TOTP), RBAC, i18n, Docker
- Vereine, Selbstregistrierung, Einladungen, Rolle Sportleiter (App `vereinsverwaltung`, aus Bennu)
- Turnier erfassen mit Ausschreibungs-PDF und Vorbelegung, Veröffentlichen, Anmeldelink/QR-Code, öffentlich ja/nein
- Stammdaten Wettkampfklassen, öffentliche Klassentabelle `/klassen`, Klassenauswahl und eigene Klassen je Turnier
- Anmeldung durch Melder per E-Mail-Link inkl. Höhermeldung, Eingangsvoraussetzungen (Schießzettel, Gebühr), anpassbare Mailtexte
- Teilnehmerliste mit Prüfung der Voraussetzungen, **Excel-Export, Nachmeldung und Storno durch den Sportleiter**
- Startseite mit öffentlichen Turnieren als Liste oder Kalender
- **Ergebniserfassung**, Rangliste, Freigabe, öffentliche Ergebnislisten, Excel-Ergebnisliste und Weitermeldeliste

Damit ist der **MVP (01, 3a) vollständig umgesetzt**; die Rückmeldung aus dem praktischen Einsatz steht noch aus.

**Entschieden, aber noch nicht umgesetzt**
- Startseite: nächste Turniere je Rolle, News (01, 3.8)

**Offene Fragen**
- Löschfristen nach DSGVO (02a, 7)
- Höhermeldung am gemeinsamen Schützen: sichtbar für andere Melder (02a, 7)
- Weitermeldung auch Kreis → Land (01, 3.3)?
- Mail an die Melder, wenn ein Turnier abgesagt wird (01, 3.2)?
- Wertung kombinierter Wettbewerbe (später, 01, 3.5)
- Reihenfolge der Auflagen innerhalb einer Entfernung bestätigen (01, 3.3.3)
- Projektrahmen: Zeitpunkt des ersten Turniers, Hosting, SMTP (04, 02 Abschnitt 5)

## Entscheidungslog

| Datum | Entscheidung | Begründung |
|---|---|---|
| 2026-12-13 | Sportleiter-Login bleibt bei Passwort + 6-stelligem Code per E-Mail wie in Bennu; ersetzt den geplanten Anmeldelink | Wunsch Auftraggeber; erprobt, funktioniert auch, wenn die Mail auf einem anderen Gerät ankommt |
| 2026-12-13 | „Passwort vergessen“ per E-Mail-Link für Sportleiter und Administratoren | Vorgabe Auftraggeber (01, 2.1) |
| 2026-12-13 | Zwei Hilfeseiten: öffentlich (Anmeldung, Registrierung) und für angemeldete Benutzer (Turniere, Exporte, Verwaltung) | Vorgabe Auftraggeber (01, 3.9) |
| 2026-12-13 | Scheibennummer im Excel-Export der Teilnehmer, automatisch aus Entfernung/Auflage, höchstens vier je Scheibe; ganze Auflagen ab 60 cm gemeinsam (jede Entfernung), 40 cm und Spots (auch Compound 50 m) eine je Schütze | Vorgabe Auftraggeber; Berechnung ist ein Vorschlag (01, 3.3.3) |
| 2026-12-13 | Keine Mindestringzahl für die Weitermeldung | Vorgabe Auftraggeber |
| 2026-12-13 | 💡 Ergebnisse: Freigabe erst nach dem Meldeschluss und nur vollständig; danach gesperrt, Korrektur über Zurücknehmen der Freigabe | Vorschlag; verhindert nachträgliche Änderungen an einer öffentlichen Liste (01, 3.5) |
| 2026-12-13 | Löschen nur nach ausdrücklicher Bestätigung; bei Turnier, Verein, Benutzer, Rolle und Storno durch den Sportleiter zusätzlich mit Häkchen | Vorgabe Auftraggeber (01, 4.3) |
| 2026-12-13 | Turniermaske in Reitern nach Aufgaben (Übersicht, Grunddaten, Klassen & Wertung, Anmeldung) statt fünf Karten untereinander; Status nur noch in der Übersicht | Auswahl Auftraggeber; die alte Maske war unübersichtlich (01, 3.2) |
| 2026-12-13 | Reihenfolge: erst Teilnehmerliste fertigstellen (Export, Nachmeldung, Storno), danach Ergebniserfassung als eigenes Paket | Vorgabe Auftraggeber |
| 2026-12-13 | Excel-Export der Teilnehmerliste sortiert wie die Bildschirmliste (Entfernung → Auflage → Altersklasse) | Vorgabe Auftraggeber; passt zur Scheibeneinteilung, ersetzt „nach Klassennummer und Name“ |
| 2026-12-13 | bXXX-Klassen werden in der Rangliste bei der Zielklasse gewertet | Vorgabe Auftraggeber; entspricht der WSV-Tabelle |
| 2026-12-13 | Eigene Klassen: Rangliste getrennt je WSV-Basisklasse | Vorgabe Auftraggeber; keine Wertung über Alter und Geschlecht hinweg |
| 2026-12-13 | 💡 Nachmeldung sofort bestätigt ohne Voraussetzungen, E-Mail optional; Storno durch den Sportleiter mit Mail an den Melder | Vorschlag, mit dem Arbeitsplan freigegeben |
| 2026-12-13 | Turnier mit Anmeldungen: absagen statt löschen | Anmeldungen und Schießzettel gingen sonst ohne Hinweis verloren |
| 2026-12-13 | Gebühr 0 € = keine Überweisung als Voraussetzung; Mailtexte (Betreff, Einleitung, Schluss) je Verein, am Turnier überschreibbar; Pflichtangaben fügt das System ein | Vorgabe Auftraggeber |
| 2026-12-13 | Turnier „öffentlich ja/nein“: öffentliche in Liste/Kalender auf der Startseite, nicht öffentliche nur über den Link; Klassentabelle `/klassen` ersetzt das PDF „WSV-Jahrgangsstufen“ | Vorgabe Auftraggeber |
| 2026-12-13 | Zugelassene Klassen je Turnier: alle WSV-Klassen vorbelegt, abwählbar; abgewählte Klasse = keine Anmeldung (keine Ausweichregel); eigene Klassen als Wahlklassen auf Basis von WSV-Klassen, Vorlagen je Verein | Vorgabe Auftraggeber (z. B. 40er Vollscheibe ohne Weitermeldung); ersetzt „keine Auswahl angebotener Klassen“ |
| 2026-12-13 | Klassen ohne Gültigkeit (alle gelten immer); Sportjahr des Turniers aus dem Termin vorbelegt, aber editierbar (±1 Jahr) | Vorgabe Auftraggeber: Turniere können schon zum folgenden Sportjahr zählen |
| 2026-12-13 | Klassen sind altersabhängig, nicht jahresabhängig; Jahrgänge werden je Sportjahr berechnet; Referenz = Sportjahr des Turniers (aus dem Termin, Beginn 1. Oktober) | Vorgabe Auftraggeber; kein Modell `SportYear`, keine Klassentabelle je Jahr |
| 2026-12-13 | Keine Bankdaten im System; Zahlungszuordnung manuell über Verwendungszweck (Turnierbezeichnung + Anmeldenummer) | Datensparsamkeit; Bankverbindung steht in der Ausschreibung |
| 2026-12-13 | Keine Ablehnung von Dokumenten nach Meldeschluss; stattdessen Erinnerungsmail an den Sportleiter einige Tage vorher | Späte Ablehnung wäre benachteiligend für den Teilnehmer |
| 2026-12-13 | Zugehörigkeit wählt der Melder; Jugend = Schüler, Jugend, Junioren; Ablehnung zum Meldeschluss auch bei nicht entrichteter Gebühr; Option „Gebühr vor Ort“ → Anmeldung gleich fix; ungeprüftes Dokument gilt als gültig; Sammelmeldung weist Betrag je Teilnehmer aus; vorläufige Anmeldungen bis Meldeschluss in der Startliste | Vorgabe Auftraggeber; Details in 01, 3.3.2 |
| 2026-12-13 | Dokumente = Schießzettel als Foto oder PDF-Scan, austauschbar bis Meldeschluss; ohne gültiges Dokument zum Meldeschluss wird die Anmeldung abgelehnt; keine datenschutzsensiblen Dokumente | Vorgabe Auftraggeber |
| 2026-12-13 | Gebühren je Klassengruppe (i. d. R. Jugend/Erwachsene) und Zugehörigkeit (z. B. Kreis-/Vereinsmitglied vs. extern); keine Erstattung in Version 1 | Vorgabe Auftraggeber |
| 2026-12-13 | Eingangsvoraussetzungen je Turnier: Dokument-Upload (Prüfung durch Sportleiter, Ablehnung mit Info an den Teilnehmer) und/oder Gebühr (Zahlungseingang bestätigt der Sportleiter); danach Mail „Finale Bestätigung der Anmeldung“ | Vorgabe Auftraggeber; Details in 01, 3.3.2 |
| 2026-12-13 | Ausschreibungs-PDF wird beim Anlegen/Bearbeiten des Turniers und bei der Anmeldung eines Schützen neben den Eingabefeldern angezeigt | Vorgabe Auftraggeber; Werte direkt am Original prüfen, Ausschreibung bei der Anmeldung im Blick |
| 2026-12-13 | Liga-Wettkämpfe und Vereinsmeisterschaften werden als Turnier angelegt (`Tournament.kind`) | Alle Interessierten melden sich auf demselben Weg an. Die Liga-Meldung selbst macht der Sportleiter außerhalb des Systems |
| 2026-12-13 | Ergebnisse der Vereinsmeisterschaft werden im System erfasst und sind die Freigabe zur Weitermeldung zur Kreismeisterschaft; Attribut „Weitermeldung“ je Anmeldung (`Registration.forwarding_requested`) | Vorgabe Auftraggeber |
| 2026-12-13 | 💡 Liga-Saison = ein Turnier (Termin erster bis letzter Wettkampftag), keine Ergebniserfassung bei Ligen | Vorschlag; Ergebnisse liegen im Liga-System |
| 2026-12-13 | PDF-Vorbelegung als reines Python-Modul ohne Modelle in App `tournaments`; Bibliothek `pdfplumber` | Regeln vorab gegen echte Beispiele absichern; Anbindung folgt mit dem Datenmodell |
| 2026-12-13 | Getrennte Wettkampftage (> 3 Tage Abstand) werden nicht als Bereich vorbelegt: erster Tag + `additional_dates` + Warnung | Liga-Einladungen mit 2 Wettkampftagen im Abstand von Monaten |
| 2026-12-13 | Keine allgemeine PLZ-Suche für den Ort, nur im Zusammenhang (Ort-Schlüsselwort, Terminzeile, „finden … statt“) | PLZ im Briefkopf (Absender) führte zu falschem Ort |
| 2026-12-13 | Titel-Fallback = Dateiname (außer Zufalls-ID) | Flyer und Rundschreiben haben keinen erkennbaren Titel |
| 2026-12-13 | Meldeschluss ist immer ein ganzer Tag, keine Uhrzeit; Anmeldung bis einschließlich dieses Tages | Vorgabe Auftraggeber |
| 2026-12-13 | Startseite: oben die nächsten Turniere für angemeldete Benutzer (nach Datum, direkt anspringbar), Kurzbeschreibung von Ibis, News-Feed nach Vorbild Bennu | Vorgabe Auftraggeber; Details in 01, 3.8 |
| 2026-12-13 | News schreibt nur der Administrator, Sportleiter nicht | Vorgabe Auftraggeber |
| 2026-12-13 | Anmeldelink per Mail führt direkt zum Anmeldeformular (Ziel im Link, automatisches Einlösen statt Klick auf einer Zwischenseite) | Wunsch Auftraggeber; Zwischenschritt störte. Kompromiss: JS-ausführende Mail-Scanner können den Link verbrauchen → neuen anfordern |
| 2026-12-13 | Teilnehmerliste sortiert nach Entfernung (kurz zuerst) → Auflage → Altersklasse; Daten aus der WSV-Tabelle je Wettkampf; Feld/3D nach Pflock; zusammengelegte Klassen wie Zielklasse | Vorgabe Auftraggeber (Scheibeneinteilung); Details in 01, 3.3.3 |
| 2026-12-13 | Auch für die Weitermeldung (Kreismeldung) nur das Geburtsjahr, kein Geburtsdatum; Auflagentyp kommt aus den Stammdaten | Vorgabe Auftraggeber (bestätigt 01, 3.3 „kein Geburtsdatum“) |
| 2026-12-03 | Vereinsmodell aus Bennu: `Region`-Hierarchie, `Verein` mit M2M `mitarbeiter`, globale Gruppe „Sportleiter“ mit `manage_own_verein`; ersetzt `Club`/`ClubMembership` | Wunsch Auftraggeber; bewährter Code |
| 2026-12-03 | Registrierung wie Bennu: Selbstregistrierung mit Vereinsanlage + Captcha; Einladung durch Sportleiter (7 Tage) | Wunsch Auftraggeber |
| 2026-12-03 | Abweichend von Bennu: Name/Kennung/Region und Anlegen/Löschen von Vereinen nur durch Admin; Sportleiter kann sich nicht selbst entfernen; keine SVG-Logos | Sicherheit, weniger Abhängigkeiten |
| 2026-12-03 | Optik nach Bennu-Styleguide (Poppins/Bitter, Dark Mode, Kachel-Verwaltung), Name „Ibis“, Logo `docs/ibis.PNG` | Wunsch Auftraggeber |
| 2026-11-29 | Datenmodell V1: Apps clubs/masterdata/tournaments/registrations/results; Melder (`Registrant`) ohne Django-User; Personenschlüssel (Landesverband, Mitgliedsnr.); Snapshot der Schützendaten je Anmeldung; Platz wird berechnet | Siehe `02a-datenmodell.md` |
| 2026-11-29 | Verein des Teilnehmers als Freitext, nicht als `Club` | Teilnehmer kommen auch aus Vereinen außerhalb des Systems |
| 2026-11-29 | Höhermeldung entfällt automatisch, wenn das Ziel nicht mehr stärker als die eigene Altersklasse ist | Vorgabe Auftraggeber |
| 2026-11-29 | Ein Turnier = genau ein Wettkampf; mehrere Wettkämpfe = mehrere Turniere | Bestätigt durch Auftraggeber |
| 2026-11-29 | Begriffe: **Wettkampf** = Halle/WA im Freien/Feldbogen/3D (am Turnier); **Disziplin** = Recurve/Compound/… (am Start) | Sprachgebrauch Auftraggeber |
| 2026-11-29 | Ergebnis = Wert 1 (Standard Ringe) + optionaler Wert 2 mit eigenem Typ (Punkte/Zeit), konfigurierbar je Turnier | Ermöglicht später kombinierte Wettbewerbe (Bogen + Laufen) |
| 2026-11-29 | Selbstanmeldung ist der Hauptweg; Sammelmeldung durch eine Person über „Meine Schützen“ möglich | Vorgabe Auftraggeber |
| 2026-11-29 | Höhermeldung bleibt im selben Geschlecht | Vorgabe Auftraggeber |
| 2026-11-29 | Mitgliedsnummer steht auf dem Schützenausweis, hat keine innere Struktur; Prüfung nur auf Format | Angabe Auftraggeber |
| 2026-11-29 | Schützen anderer Landesverbände zugelassen; Pflicht: Landesverband + Mitgliedsnummer; Personenschlüssel = (Landesverband, Mitgliedsnr.) | Ohne Mitgliedsnummer kein Versicherungsschutz |
| 2026-11-29 | WSV-Mitgliedsnummer: nur Ziffern, 12–16 Stellen (Grenzen konfigurierbar), Speicherung als Text | Angabe Auftraggeber; genaue Länge noch unbekannt |
| 2026-11-29 | In einem Turnier können beliebig viele Klassen antreten; keine „angebotenen Klassen“, Ausweichregel entfällt | Vorgabe Auftraggeber |
| 2026-11-29 | Leistungsstärkste Klasse = Herren bzw. Damen der jeweiligen Disziplin; Regeltext SpO 0.7.1.1 wird auf Bogen übertragen | Vorgabe Auftraggeber; SpO-Grafik gilt nur für Schusswaffen |
| 2026-11-29 | Höhermeldung wird am Schützen gespeichert (nicht je Anmeldung); die Klasse ermittelt das System | SpO 0.7.1.1: verbindlich für alle Bogenwettbewerbe; WSV: gilt bis auf Widerruf |
| 2026-11-29 | Ergebnislisten sind öffentlich ohne Login sichtbar | Vorgabe Auftraggeber |
| 2026-11-29 | Schützen werden über die WSV-Mitgliedsnummer identifiziert (Pflichtfeld, eindeutig) | Zuverlässiger Personenschlüssel für die Dublettenprüfung |
| 2026-11-29 | Nur Geburtsjahr, kein Geburtsdatum speichern | Datensparsamkeit; reicht für die Klasse |
| 2026-11-29 | Mehrfachmeldungen: Melder/Person/Start getrennt; Dublette = gleiche Person + gleiche Klasse im selben Turnier | Kinder-Anmeldung und Mehrfachstart erlaubt, Doppelmeldung verhindert |
| 2026-11-29 | Version 1 belegt Termin, Ort und Anmeldeschluss textbasiert über Schlüsselbegriffe vor, ohne KI | Vorgabe Auftraggeber; keine externen Dienste/Kosten |
| 2026-11-29 | Excel-Export als `.xlsx`, nur Daten, keine Vorlage | Vorgabe Auftraggeber |
| 2026-11-29 | Am Anfang ist der Sportleiter auch Ergebniserfasser | Vorgabe Auftraggeber; eigene Rolle später möglich |
| 2026-11-29 | Sportleiter-Login zweistufig: Passwort + Link per E-Mail (ersetzt den PIN) | Vorgabe Auftraggeber |
| 2026-11-29 | MVP = Anmeldung je Teilnehmer, Excel-Export Teilnehmerliste mit Klassen, zentrale Ergebniserfassung, Excel-Export Ergebnisliste | Vorgabe Auftraggeber |
| 2026-11-29 | Sportleiter haben einen Account und erhalten einen Anmeldelink per E-Mail | Vorgabe Auftraggeber |
| 2026-11-29 | Teilnehmer haben keinen Account und melden sich per E-Mail-Link an (Magic Link) | Niedrige Hürde für Schützen |
| 2026-11-29 | Ergebnisse erfasst zunächst ein zentraler Anwender; dezentrale Erfassung ggf. später | Einfacher Start, entspricht dem heutigen Ablauf |
| 2026-11-29 | Teilnehmer melden sich selbst an | Vorgabe Auftraggeber |
| 2026-11-29 | Für die Höhermeldung gelten die DSB-Regeln | Vorgabe Auftraggeber |
| 2026-11-29 | Grundlage der Klassen: WSV-Jahrgangsstufen 2027 (`docs/WSV-Jahrgangsstufen_2027_v1.pdf`) | Vorgabe Auftraggeber |
| 2026-11-29 | Je Teilnehmer genau eine Wettkampfklasse pro Anmeldung | Vorgabe Auftraggeber |
| 2026-11-29 | Ergebnis = eine, höchstens zwei Summen. Keine Modellierung von Turnierart/Passen | Bewusst schlanker Umfang |
| 2026-11-29 | Turnier wird über eine hochgeladene Ausschreibungs-PDF angelegt, Eckdaten werden automatisch ausgelesen | Vorgabe Auftraggeber |
| 2026-11-29 | Rolle „Sportleiter“ je Verein, mehrere Personen möglich | Vorgabe Auftraggeber |
| 2026-11-29 | Das System steht mehreren Vereinen zur Verfügung (eine Installation) | Vorgabe Auftraggeber |
| 2026-11-29 | Projekt baut auf der vorhandenen Basis auf (Django/Ninja + SvelteKit) | Auth, MFA, Rechte und Deployment sind schon gelöst |
| 2026-11-29 | Projektdokumentation liegt in `docs/projekt/`, aufgeteilt in fachlich / technisch / Stand / Sonstiges | Wunsch Auftraggeber |

## Nächste Schritte

1. Turniermaske, Anmeldung und Teilnehmerliste im Browser durchspielen (Rückmeldung Auftraggeber)
2. Ergebniserfassung an einem echten Turnier ausprobieren
3. Startseite: nächste Turniere je Rolle, News (01, 3.8; Vorlage in Bennu: App `homepage`)
4. Betrieb: täglicher Cron für `python manage.py process_registrations` (ohne ihn keine Erinnerungsmails), PostgreSQL, gemeinsamer Cache für
   Rate-Limits (`CACHE_BACKEND`), SMTP, Löschfristen. Docker-Setup nach der Änderung von `DB_PATH` einmal prüfen

## Verlauf

### 2026-12-13 – Anmeldung an Bennu angeglichen
- Code erneut senden, gestaltete Code-Mail, Sperre nach 10 Fehlversuchen (auch im Django-Admin), Benutzername ohne Groß-/Kleinschreibung.

### 2026-12-13 – Passwort vergessen
- `accounts/password_reset.py`, Seiten `/passwort-vergessen` und `/passwort-neu`, Abschnitt in der Hilfe.
- Erneuerte Refresh-Tokens werden jetzt dem Benutzer zugeordnet (`backend/api.py`), sonst ließen sich nicht alle Sitzungen beenden.

### 2026-12-13 – Hilfeseiten
- `/hilfe` und `/hilfe/verwaltung`, Texte in `frontend/src/lib/help/`.
- Falsche Hinweise berichtigt: Registrierung („Ligaleiter wird informiert“) und Logo (SVG ist nicht erlaubt), beides Reste aus Bennu.

### 2026-12-13 – Ergebniserfassung
- App `results` (`Result`, `ranking.py`, `exports.py`, `api.py`), Seiten `/verwaltung/turniere/[id]/ergebnisse` (Erfassung, Rangliste, Freigabe, Exporte),
  `/ergebnisse` und `/turniere/[id]/ergebnisse` (öffentlich). „Meine Anmeldungen“, Turnierliste und Kalender verlinken die Ergebnisse.
- Behoben: Turnier mit eigener Klasse ohne Angabe zur Weitermeldung ändern endete per API in einem Serverfehler.

### 2026-12-13 – Sicherheitsabfrage vor dem Löschen
- `ConfirmModal` mit Pflicht-Häkchen (`acknowledge`). Fehlende Rückfragen ergänzt: Ausschreibung, Klassenvorlage, Logo, Einladung, Mailtext.
- Behoben: Verein mit Turnieren löschen endete in einem Serverfehler, nachdem das Logo schon gelöscht war. Jetzt klare Meldung.

### 2026-12-13 – Turniermaske neu gegliedert
- Seite `/verwaltung/turniere/[id]` in Reiter aufgeteilt (`?bereich=`), Formularzustand in `lib/tournamentForm.svelte.ts`, Reiter unter
  `lib/components/tournament/`. Nach dem Anlegen geht es zur Übersicht des neuen Turniers.
- Behoben: Knöpfe im Formular (z. B. „Eigene Klasse anlegen“) lösten ungewollt das Speichern aus. „Vorschläge übernehmen“ ändert bei
  bestehenden Turnieren nur noch Grunddaten. Meldungen verdecken die Speicherleiste nicht mehr.

### 2026-12-13 – Dokumente geprüft, Teilnehmerliste fertiggestellt
- Dokumente 01–03 mit dem Code abgeglichen, Widersprüche beseitigt, Wertung von bXXX- und eigenen Klassen festgelegt.
- Teilnehmerliste: Excel-Export (`registrations/exports.py`), Nachmeldung (`LateRegistrationModal.svelte`) und Storno durch den Sportleiter,
  neuer Mailtext `STORNIERT`. Anlage eines Starts und Sortierung liegen gemeinsam in `registrations/services.py`.
- Behoben: `/media/` lieferte auch Schießzettel ohne Login aus (jetzt nur Vereinslogos). Verschobener Meldeschluss wird erneut verarbeitet.
  Keine Ablehnungsmails bei abgesagten Turnieren. Turnier mit Anmeldungen nicht mehr löschbar.
- Docker: `FRONTEND_URL` gesetzt (Links in Mails zeigten auf den Dev-Server), Datenbank über `DB_PATH` in einem Volume-Verzeichnis.
  Der Container-Start ist noch **nicht getestet** (kein Docker auf dem Entwicklungsrechner).

### 2026-12-13 – Gebühr 0 €, anpassbare Mailtexte
- Gebühr 0 € (z. B. Vereinsmitglieder): keine Überweisung nötig, Anmeldung ggf. sofort bestätigt; Anzeige „kostenfrei“.
- Mailtexte: Modell `MailText`, Standardtexte in `registrations/mail_texts.py`, Pflege auf der Vereinsseite und unter
  `/verwaltung/turniere/[id]/mailtexte`, Vorschau mit Beispieldaten. Freitexte werden maskiert (kein Template-Code).

### 2026-12-13 – Öffentliche Turniere, Kalender, Klassentabelle
- `Tournament.is_public` (Standard true, neue Vereinsmeisterschaften false). Öffentliche Liste und Kalender zeigen nur öffentliche Turniere;
  nicht öffentliche bleiben über Anmeldelink/QR-Code erreichbar. In der Verwaltungsliste mit Symbol „nicht öffentlich“ markiert.
- Startseite: Begrüßung mit Kurzbeschreibung und Schaltflächen, darunter „Kommende Turniere“ als Liste oder Monatskalender.
- Klassentabelle: Meisterschaft, Pfeile, Mannschaft und Vegas-Spot aus dem PDF ausgelesen (`masterdata/0009`), Regelwerksverweise als
  `CompetitionRule`. Öffentliche Seite `/klassen` (auch im Menü), ersetzt `/verwaltung/klassen`.
- Offen: Soll die farbige Markierung „neu ab Sportjahr“ übernommen werden? Randnotizen des Verbands pflegen (z. B. als Freitext je Sportjahr)?

### 2026-12-13 – Wettkampfklassen je Turnier
- Turniermaske: Karte „Wettkampfklassen“ mit allen WSV-Klassen (Jahrgänge zum Sportjahr, Entfernung/Auflage zum Wettkampf), je Disziplin
  „alle/keine“. Gespeichert werden nur die abgewählten Klassen (neue Stammdaten-Klassen sind automatisch zugelassen).
- Eigene Klassen: Bezeichnung, Basisklassen, Entfernung, Auflage/Pflock, Weitermeldung ja/nein. Beim Speichern als Vorlage des Vereins gemerkt,
  im nächsten Turnier über „Aus Vorlage“ übernehmbar.
- Anmeldung: Bei mehreren Möglichkeiten wählt der Melder die Klasse (WSV-Klasse vorausgewählt); „ohne Weitermeldung“ blendet das Häkchen aus.
  Abgewählte Klasse ohne eigene Klasse = Disziplin nicht wählbar („Klasse nicht ausgeschrieben“).
- Teilnehmerliste: eigene Klasse mit „statt <WSV-Klasse>“, Einteilung nach ihrer Entfernung/Auflage.

### 2026-12-13 – Eingangsvoraussetzungen umgesetzt
- Turniermaske: Karte „Eingangsvoraussetzungen“ (Schießzettel mit Hinweistext, Gebühr mit Tabelle Jugend/Erwachsene je Zugehörigkeit, Gebühr vor Ort).
  Veröffentlichen nur mit vollständiger Gebührentabelle. Keine Bankdaten.
- Anmeldung: Zugehörigkeit wählen, Gebühr wird angezeigt, Schießzettel optional gleich mit hochladen. Anmeldenummer `A-0001` je Turnier,
  Verwendungszweck = Turniertitel + Anmeldenummer. Sammelmeldung: Betrag je Teilnehmer und Summe.
- Schießzettel: Bilder werden als JPEG neu kodiert (EXIF/Standort entfernt), PDF nur mit gültiger Signatur, max. 10 MB, Austausch bis Meldeschluss.
- Sportleiter: Spalte „Voraussetzungen“ in der Teilnehmerliste, Schießzettel ansehen/akzeptieren/ablehnen (mit Begründung, Mail an den Melder),
  Zahlung bestätigen/zurücknehmen, Filter „Nur zu prüfen“ (`?pruefen=1` aus der Erinnerungsmail).
- Mails: Eingangsbestätigung (bestätigt oder vorläufig mit offenen Punkten), Finale Bestätigung, Schießzettel abgelehnt, Anmeldung abgelehnt, Erinnerung.
- Entscheidung: Ungeprüfter Schießzettel gilt zum Meldeschluss als gültig; nach dem Meldeschluss keine Ablehnung des Schießzettels mehr.

### 2026-12-13 – Teilnehmerliste nach Entfernung und Auflage
- Neues Modell `masterdata.ClassSetup` mit allen 187 Angaben der WSV-Tabelle (aus dem PDF über die Spaltenpositionen ausgelesen).
- Teilnehmerliste gruppiert nach Entfernung + Auflage bzw. Pflock, innerhalb nach Altersklasse, Klasse, Name.
- Offen: Reihenfolge der Auflagen innerhalb einer Entfernung (Vorschlag: groß → klein) bestätigen.

### 2026-12-13 – Anmeldelink direkt zum Formular
- Nachtrag: „Link ungültig“ in der Entwicklung kam von der Konsolen-Ausgabe der Mail (quoted-printable, `=3D` im kopierten Link).
  Neues Dev-Backend `backend/mail_console.py` gibt Mails im Klartext aus. Zusätzlich: Token wird pro Seitenaufruf nur einmal eingelöst,
  Text-Teil der Mails ohne HTML-Entities (`&amp;`).
- Der Link in der Mail enthält das Ziel (`next`, nur `/turniere/{id}/anmelden` oder `/melder`) und wird beim Öffnen automatisch eingelöst.
  Vorher stand das Ziel nur im `sessionStorage` und ging verloren, weil der Mail-Link einen neuen Tab öffnet. Ungültiger Link → Hinweis und Formular für einen neuen Link.

### 2026-12-13 – Veröffentlichen und Anmeldelink
- Turniermaske: Status-Badge und Button „Veröffentlichen“/„Zurück auf Entwurf“. Nach dem Veröffentlichen erscheint der Link zur Anmeldung
  als Text und QR-Code (PNG/SVG), Komponente `RegistrationLink.svelte`.

### 2026-12-13 – Startseite fachlich beschrieben
- Neuer Abschnitt 01, 3.8: nächste Turniere für angemeldete Benutzer (Sportleiter, Admin, Melder) nach Datum mit direktem Sprung,
  Kurzbeschreibung von Ibis mit Links zur Turnierliste und zu „Meine Anmeldungen“, News-Feed wie bei Bennu (nur Admin pflegt, öffentlich lesbar).
- Geklärt: News schreibt nur der Administrator, nicht der Sportleiter.

### 2026-12-13 – Meldeschluss ohne Uhrzeit
- `Tournament.registration_deadline` ist jetzt ein Datum (Migration `tournaments/0004` übernimmt den Tag in Ortszeit). PDF-Vorbelegung liest keine Uhrzeit mehr, Maske mit reinem Datumsfeld.

### 2026-12-13 – Umsetzung: Anmeldung eines Teilnehmers
- Stammdaten: `Federation` (Landesverbände, WSV vorausgewählt, Muster für die Mitgliedsnummer); `determine_class` mit Höhermeldung und Wegfall.
- App `registrations`: `Registrant`, `MagicLinkToken` (nur Hash, 30 min, einmalig), `Archer` (eindeutig über Verband + Mitgliedsnummer),
  `ArcherContact` („Meine Schützen“ mit den eigenen Angaben des Melders), `Registration` (Snapshot, Weitermeldung, Einwilligung, Storno).
- Melder-Login: `POST /api/registrant/login` (gleiche Antwort für jede Adresse, Rate-Limit je IP und Adresse) → Mail mit Link →
  `/melder/login?token=…&next=…` → automatisch einlösen und weiter zur Zielseite (siehe Nachtrag unten) → eigenes JWT (`scope=registrant`, 12 h), das die
  Verwaltungs-Endpunkte nicht akzeptieren und umgekehrt.
- Anmeldung nur bei `VEROEFFENTLICHT` und vor dem Meldeschluss, mit Einwilligung zur Veröffentlichung; Dublette (gleiche Disziplin) → 409;
  zweite Disziplin nur bei Mehrfachstart. Eingangsbestätigung per Mail mit Anmeldenummer.
- Teilnehmerliste: Hinweise „Angaben weichen ab“ (Snapshot ≠ Stammdaten) und „doppelt?“ (gleicher Name + Jahrgang, andere Mitgliedsnummer).
- Frontend: `/turniere`, `/turniere/[id]/anmelden` (PDF links), `/melder/login`, `/melder`, `/verwaltung/turniere/[id]/teilnehmer`.

### 2026-12-13 – Stammdaten Wettkampfklassen
- Vorgabe: Klassen hängen am Alter, nicht am Jahr; Referenz für die Zuordnung ist das Sportjahr des Turniers.
- App `masterdata`: `Discipline`, `AgeClass` (Altersgrenzen, berechnete Jahrgänge), `CompetitionClass` (Nr., Disziplin, Altersklasse,
  Geschlecht/gemeinsame Wertung, Gültigkeit). Data-Migration mit 5 Disziplinen, 8 Altersklassen, 56 Klassen aus 01a.
  Klassenermittlung `find_competition_class` (ohne Höhermeldung). API `/api/masterdata/*` (öffentlich, nur lesen).
- `Tournament.sport_year` wird aus dem Termin berechnet (Migration füllt vorhandene Turniere). Anzeige in der Turniermaske.
- Frontend: Seite `/verwaltung/klassen` mit Sportjahr- und Disziplinauswahl. Tests: Jahrgänge 2027 = WSV-Tabelle, Klassengrenzen, Nummern.
- Korrektur: Die Weitermeldungs-Punkte standen in 01 versehentlich unter 3.4 und sind jetzt unter 3.3.
- Nachtrag: Gültigkeit der Klassen entfernt (Migration `masterdata/0003`); Sportjahr in der Turniermaske als Auswahl (berechnet ±1), `tournaments/0003`.
- Lokales Setup: `backend/.env` fehlte (nur `.env.dev`), Django startete deshalb nicht. Anleitung in README/CLAUDE.md/AGENTS.md korrigiert.

### 2026-12-13 – Umsetzung: Turnier erfassen mit Ausschreibung
- Backend: App `tournaments` mit Modell `Tournament` (Felder nach 02a, 3.3 ohne `sport_year`), API `/api/tournaments` (Liste, Anlegen, Ändern,
  Löschen, `extract`, PDF hochladen/anzeigen/löschen). Rechte wie bei Vereinen (Sportleiter nur eigene Vereine), `seed_roles` erweitert.
  PDF-Prüfung über die Dateisignatur, max. 10 MB, Zufallsdateiname, Auslieferung nur über die API (nicht `/media/`).
- Frontend: Kachel „Turniere“ in `/verwaltung`, Turnierliste, Maske mit PDF links (Drag & Drop) und Formular rechts. Vorbelegte Felder sind
  markiert und zeigen die Fundstelle; Warnungen der Auswertung als Hinweis. Beim Bearbeiten: PDF ersetzen und „Vorschläge übernehmen“.
- Tests: 31 Tests in `tournaments` (Extraktion + API), insgesamt 82 grün; `npm run check`/`lint`/`build` ohne Fehler.

### 2026-12-13 – PDF-Erkennung mit neuen Beispielen verbessert
- 7 neue Beispiele in `docs/Beispiele/`: Kreismeisterschaft Stuttgart Halle, Einladungen Landesliga A/C (Briefe), Ausschreibung Landesligen im Freien,
  Vereinsmeisterschaft Halle 2027 und im Freien 2026 (Zeitraum „ab sofort bis zum“), Flyer „Nacht der langen Pfeile“.
- Neue Muster: nummerierte Schlüsselwörter ohne Doppelpunkt, Ort über mehrere Zeilen und ohne PLZ, Ort im Satz „finden … statt“,
  Termin über Zeilenumbruch („Freitag … bis Samstag,“), Terminliste unter „Termine:“, getrennte Wettkampftage, Meldeschluss im Satz
  („bis spätestens …“), `Meldeschluß`/`Abgabe-Deadline`, PLZ im Briefkopf als Falle, gespiegelter Tabellentext, fehlender Titel.
- Regeln überarbeitet und umgesetzt (`backend/tournaments/extraction.py`), Regressionstest über alle 10 PDFs + Einzeltests (13 Tests grün).
  Details und erwartete Werte: `02-technische-anforderungen.md`, Abschnitt 3 / 3.1.
- Entscheidung Auftraggeber: Ligen und Vereinsmeisterschaften sind Turniere. Liga-Anmeldung = Interessenbekundung (Meldung zur Liga außerhalb
  durch den Sportleiter). Ergebnisse der Vereinsmeisterschaft = Freigabe zur Weitermeldung zur Kreismeisterschaft, Attribut „Weitermeldung“
  an der Anmeldung. Eingearbeitet in 01 (3.2, 3.3, 3.5, 3.7), 02a (`Tournament.kind`, `forwarding_*`, 4.4a) und in die PDF-Vorbelegung (`kind`).
- Beispiel-PDFs sind öffentlich und dürfen ins Git.

### 2026-12-03 – Vereinsverwaltung aus Bennu übernommen
- Backend: App `vereinsverwaltung` (Region, Verein, VereinsEinladung, API `/api/vereine`, `/api/regionen`, `/api/public/regionen`), Captcha, Rate-Limits, Einladungs-Mail, `seed_roles` (Gruppen Sportleiter, Admin). 51 Tests grün.
- Registrierung (`/register`) legt Benutzer + Verein an; Einladungsseite `/einladung/[token]`.
- Frontend: Bennu-Navbar, Theme-Umschalter, Kachel-Seite `/verwaltung`, Vereinsliste und -detail, Benutzerverwaltung nach `/verwaltung/benutzer` verschoben.
- Offen: Regionen müssen im Django-Admin angelegt werden (keine Seed-Daten); für Produktion gemeinsamer Cache (DB/Redis) für Rate-Limits und Captcha.

### 2026-12-03 – Dokumente bereinigt
- Widersprüche zwischen 01, 02 und 02a beseitigt (Melder-Token `scope=registrant`, Link 30 min, KI-Frage in 02 geschlossen).
- Fragen in 01, die 02a schon beantwortet, als Vorschlag (💡) mit Verweis markiert: Stornieren, Vereine, Ergebnisstatus, Rangliste.
- 01b: Jugend-Frage zu R10 hinfällig, R11 in die Regeltabelle verschoben.
- Klassenzusammenlegung (bXXX) als offener Punkt in 02a aufgenommen. Hinweis „gleicher Name + Jahrgang, andere Mitgliedsnr.“ in 02a, 4.3 ergänzt.
- AGENTS.md/CLAUDE.md: Auth-Regel um öffentliche und Melder-Endpunkte ergänzt, Dokumentliste und Admin-URL korrigiert.

### 2026-11-29 – Datenmodell
- Wegfall der Höhermeldung bestätigt.
- Datenmodell V1 erstellt: 5 neue Apps, 12 Modelle, Statusmodell Turnier, Regeln für Klasse/Höhermeldung/Anmeldung/Rangliste, Rechte.

### 2026-11-29 – Begriffe Wettkampf / Disziplin
- Begriffe vereinheitlicht: „Bogenart“ heißt jetzt durchgängig „Disziplin“, Halle/3D usw. heißen „Wettkampf“.

### 2026-11-29 – Geschlecht, Sammelmeldung, zweiter Wert
- Höhermeldung im selben Geschlecht bestätigt.
- Selbstanmeldung + Sammelmeldung (deckt auch Meisterschaften ab).
- Zweiter Ergebniswert ist für kombinierte Wettbewerbe gedacht (z. B. Ringe + Laufzeit), daher typisiert (Punkte/Zeit).

### 2026-11-29 – Andere Landesverbände
- Schützen anderer Landesverbände dürfen teilnehmen. Mitgliedsnummer des eigenen Landesverbands ist Pflicht (Versicherung).
- Personenschlüssel erweitert auf Landesverband + Mitgliedsnummer. Formatprüfung je Verband.

### 2026-11-29 – Höhermeldung nach DSB
- Quellen: DSB-SpO (Stand 01.01.2026) 0.7.1/0.7.1.1, DSB-Formular, WSV-Antrag.
- Altersregel bestätigt. Regeln R1–R11 und Algorithmus in `01b-hoehermeldung.md`.
- Die Ausweichregel (Klasse nicht ausgeschrieben) hätte „angebotene Klassen“ je Turnier gebraucht. Das entfällt: In jedem Turnier können beliebig viele Klassen antreten.
- Korrektur durch den Auftraggeber: Die SpO-Grafik S. 22 gilt nur für Schusswaffen. Teil 6 hat keine eigene Wechselregel.
  Abstraktion für Bogen: leistungsstärkste Klasse = Herren/Damen der jeweiligen Disziplin.

### 2026-11-29 – Beispiel-Ausschreibungen ausgewertet
- 3 PDFs in `docs/Beispiele/` (WSV-LM Halle, KM Breisgau/SBSV, KM Öhringen/WSV). Alle haben eine Textebene.
- Erkenntnis: Nur eines nutzt „Schlüsselwort: Wert“. Termin und Ort stehen oft ohne Schlüsselwort unter dem Titel.
  „Meldeschluss“ ist überall vorhanden. Der Ort lässt sich am besten über die PLZ finden.
- Regeln verfeinert, Startgeld aus der Vorbelegung gestrichen, erwartete Testwerte notiert (`02-technische-anforderungen.md`, Abschnitt 3.1).
- Neue Fragen: Meisterschaften werden über Vereine/Kreisreferenten gemeldet, nicht von Schützen selbst. Ein Beispiel stammt aus dem SBSV (Baden).

### 2026-11-29 – Sportleiter-Login, Excel, PDF-Vorbelegung, Mehrfachmeldungen
- Sportleiter: Passwort + Link. Sportleiter = Erfasser. Excel nur Daten.
- PDF-Vorbelegung regelbasiert in Version 1 (Konzept in `02-technische-anforderungen.md`, Abschnitt 3).
- Mehrfachmeldungen diskutiert: Vorschlag, Melder (E-Mail), Person und Start zu trennen; Dubletten-Regel = gleiche Person + gleiche Klasse.
- Bestätigt. Personenschlüssel = WSV-Mitgliedsnummer, dazu nur das Geburtsjahr (kein Geburtsdatum).

### 2026-11-29 – Login, Ergebniserfassung, MVP
- Zentrale Ergebniserfassung, Login per E-Mail-Link (Teilnehmer ohne Account, Sportleiter mit Account).
- MVP festgelegt (4 Punkte, siehe `01-fachliche-anforderungen.md`, Abschnitt 3a).
- Ist-Zustand: Papier, übergangsweise Excel.
- Technisches Konzept für Magic Link und Excel-Export ergänzt (`02-technische-anforderungen.md`, Abschnitte 2a/2b).

### 2026-11-29 – Grundumfang
- Vorgaben des Auftraggebers: mehrere Vereine, Sportleiter je Verein, PDF-Ausschreibung mit automatischer Auswertung,
  Turnierart offen lassen, Anmeldung + Ergebnis (1–2 Summen), Wettkampfklasse je Teilnehmer, Höhermeldung nach DSB.
- WSV-Klassentabelle 2027 ausgewertet und übertragen.
- Datenmodell-Entwurf erstellt.

### 2026-11-29 – Kick-off
- Dokumentationsstruktur angelegt, erste Annahmen und offene Fragen gesammelt.
