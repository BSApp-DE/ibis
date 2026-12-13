# Technische Anforderungen

> Stand: 2026-12-13

## 1. Vorhandene technische Basis ✅

Das Projekt baut auf dem bestehenden Grundgerüst in diesem Repository auf (Details: `CLAUDE.md`).

| Bereich | Technik |
|---|---|
| Backend | Django 6, Django Ninja (REST/OpenAPI), django-ninja-jwt |
| Frontend | SvelteKit 2, Svelte 5 (Runes), TypeScript, Bootstrap 5 / Sveltestrap |
| Datenbank | SQLite (Dev); PostgreSQL/MySQL für Produktion |
| Auth | JWT (Access 15 min, Refresh 7 Tage rotierend), MFA verpflichtend (E-Mail-PIN oder TOTP) |
| Rechte | Django Groups & Permissions, im Frontend `auth.hasPermission()` / `PermGuard` |
| i18n | svelte-i18n, DE + EN |
| Deployment | Ein Docker-Container: Django liefert API + SPA (whitenoise) |

Bereits vorhandene Module: `accounts` (Login, MFA, Profil), `user_management` (Benutzer, Rollen, Rechte).

## 2. Mandantenfähigkeit (mehrere Vereine)

- ✅ Mehrere Vereine in **einer** Installation und Datenbank, keine getrennten Instanzen
- ✅ Djangos Gruppen/Permissions sind global. Die vereinsbezogene Rolle „Sportleiter“ wird über `Verein.mitarbeiter` (M2M)
  abgebildet, die globale Gruppe „Sportleiter“ mit `vereinsverwaltung.manage_own_verein` markiert die Rolle (aus Bennu). Die Prüfung „darf dieser User Turnier X bearbeiten?“ läuft als Objekt-Check
  im API-Code. Die globale Permission (z. B. `tournaments.add_tournament`) bleibt zusätzlich bestehen.
- 💡 `/api/auth/me` um die Vereinszuordnungen erweitern, damit das Frontend die Ansicht filtern kann.

## 2a. Login per E-Mail-Link (Magic Link) ✅

**Teilnehmer (ohne Account):**
- Eingabe der E-Mail-Adresse → Mail mit einem einmal gültigen Link (30 min gültig)
- Link öffnen → Backend prüft das Token → gibt ein **Teilnehmer-Token** mit eingeschränktem Umfang aus (nur eigene Anmeldungen,
  Anmeldung zu Turnieren). Kein Django-`User`. Identität ist die E-Mail-Adresse.
- ✅ Modelle `Registrant` (Melder, nur E-Mail) und `MagicLinkToken(registrant, token_hash, expires_at, used_at)`,
  siehe [02a-datenmodell.md](02a-datenmodell.md), Abschnitt 3.4. Gespeichert wird nur ein Hash des Tokens.
- 💡 Das Teilnehmer-Token ist ein eigener JWT-Typ (Claim `scope=registrant`, `email=…`) und wird von den bestehenden `JWTAuth`-Endpunkten
  **nicht** akzeptiert. Die Teilnehmer-Endpunkte bekommen eine eigene Auth-Klasse.

**Sportleiter (mit Account):**
- Haben einen Django-`User` (angelegt durch Admin bzw. per Einladungsmail).
- ✅ Login in zwei Schritten: **Passwort**, danach **Link per E-Mail** als zweiter Faktor.
  ⚠️ **Noch nicht umgesetzt** (Stand 2026-12-13): `accounts/mfa.py` verschickt weiterhin den 6-stelligen PIN.
- Umsetzung: Der bestehende MFA-Ablauf wird erweitert. `POST /api/auth/login` legt die `MFAChallenge` an und verschickt statt des
  6-stelligen PIN einen Link mit Token. Der Link öffnet eine Frontend-Seite, die `POST /api/auth/mfa/verify` aufruft.
  💡 Der Link sollte nur in dem Browser gelten, in dem das Passwort eingegeben wurde (Bindung an das `mfa_token` aus Schritt 1).
  Sonst könnte jemand, der nur die Mail abfängt, die Sitzung übernehmen.
- ❓ Bleiben TOTP und PIN als Alternative für Admins erhalten? Vorschlag: ja, TOTP optional. Der Link ersetzt den E-Mail-PIN.

**Sicherheit:**
- Rate-Limit für das Anfordern von Links (je E-Mail und je IP)
- Gleiche Antwort, egal ob die E-Mail bekannt ist (keine Rückschlüsse auf vorhandene Adressen)
- Link nur einmal verwendbar, kurze Gültigkeit, HTTPS
- Der Link führt **direkt zur Zielseite** (z. B. Anmeldeformular des Turniers, Parameter `next`, nur interne Pfade `/turniere/{id}/anmelden` oder `/melder`).
  Das Token wird per JavaScript (POST) eingelöst, nicht schon beim Abruf der Seite. Einfache Mail-Scanner, die nur die Adresse abrufen,
  verbrauchen es daher nicht. Scanner, die JavaScript ausführen, können es verbrauchen; dann fordert der Melder einen neuen Link an (bewusster Kompromiss, 2026-12-13).

## 2b. Excel-Export ✅

- ✅ Bibliothek: `openpyxl` (`.xlsx`), reine Datentabelle ohne Formatierung/Vorlage
- Download-Endpoints je Turnier: `GET /api/tournaments/{id}/export/participants` (✅ `registrations/exports.py`), `…/export/results` und `…/export/forwarding` (✅ `results/exports.py`; Zeiten als Excel-Dauer)
- Texte werden immer als Text geschrieben, nie als Formel (Angaben der Melder können mit `=` beginnen)
- Zugriff nur für den Sportleiter des Ausrichters / den Ergebniserfasser

## 3. PDF-Auswertung der Ausschreibung

Ziel: Aus dem hochgeladenen PDF Datum, Anmeldefrist, Ort usw. vorbelegen (fachlich siehe 01, Abschnitt 3.2).

✅ Version 1: **regelbasiert, ohne KI**, keine externen Dienste.
✅ **Umgesetzt** in `backend/tournaments/extraction.py` (`extract_from_pdf`, `extract_from_text`), Tests in `backend/tournaments/tests.py`
(`python manage.py test tournaments`). Die Auswertung läuft beim Hochladen in der Turniermaske (`POST /api/tournaments/extract`).

1. **Textextraktion:** `pdfplumber` (liefert Text zeilenweise, auch aus Tabellen). Gescannte Bild-PDFs ohne Textebene
   werden erkannt („kein Text gefunden“, `has_text = false`) → manuelle Eingabe. Keine OCR in Version 1.
2. **Schlüsselbegriff-Suche:** Je Feld wird eine Liste von Schlüsselbegriffen gesucht, als **ganzes Wort am Zeilenanfang**.
   Eine **Nummerierung davor** (`1. Termin`, `8. Meldeschluss:`) wird übersprungen. Inhalte in Klammern werden ignoriert.

   | Feld | Schlüsselbegriffe (erweiterbar) | Doppelpunkt | Wert-Erkennung |
   |---|---|---|---|
   | Termin | Termin(e), Datum, Wettkampftag(e), Turniertag(e), Veranstaltungstag(e), Zeitraum | optional | Datum(sbereich), auch über Folgezeilen |
   | Meldeschluss | Meldeschluss/-schluß, Anmeldeschluss/-schluß, Meldefrist, Anmeldefrist, Nennschluss, Deadline, Anmeldung bis, Meldungen bis; auch mit Vorsilbe (`Abgabe-Deadline`) | optional | erstes Datum (eine Uhrzeit wird ignoriert, der Meldeschluss ist immer ein ganzer Tag) |
   | Ort | Ort, Austragungsort, Veranstaltungsort, Wettkampfort, Wettkampfstätte, Sportstätte, Austragungsstätte, Adresse, Anschrift | **Pflicht** | Rest der Zeile + Folgezeilen bis zur PLZ |
   | Titel | …meisterschaft(en), …turnier, …cup, …pokal, …liga | – | Zeile im Kopfbereich |
   | Turnierart | …liga/Landesligen → `LIGA`, Vereinsmeisterschaft → `VEREINSMEISTERSCHAFT`, sonst `TURNIER` | – | Titel, dann Kopfbereich |
   | Wettkampf | Feldbogen → `FELD`, 3D → `3D`, im Freien/Outdoor → `WA_FREIEN`, Halle/Hallenrunde/Hallenturnier → `HALLE` | – | erst im Titel, dann in den ersten 25 Zeilen |
   | Startgeld | – | – | wird **nicht** vorbelegt (je Klasse verschieden) |

   „Halle“ ist **kein** Schlüsselbegriff für den Ort mehr (Treffer wie „Die Halle darf nur mit Hallenschuhen …“).
   „am“ ist kein Termin-Schlüsselwort mehr (zu allgemein). Dafür gibt es den Kopfbereich-Fallback.
3. **Datumserkennung (deutsche Formate):** `15.11.2026`, `15.11.26`, `15. November 2026`, `06.Dezember 2026`, `15. Nov. 2026`,
   `Sa., 15.11.2026`, Bereiche `23.-24. Januar 2027` / `15.–16.11.2026` / `30.11.–01.12.2026` / `15. und 16. November 2026`.
   Fehlt das Jahr, wird das häufigste Jahr des Dokuments genommen. SpO-Nummern (`6.20.30`, `0.10.10`) werden als ungültiges Datum verworfen.
4. **Plausibilität:** Meldeschluss ≤ Termin-Ende, sonst wird er verworfen (Warnung). Termin vor dem Ausstellungsdatum → Warnung.
   Findet sich kein Treffer, bleibt das Feld leer (nicht raten).

- Die Schlüsselbegriffe liegen als Python-Konstanten oben in `extraction.py`. So lassen sie sich ohne Änderung der Logik erweitern.
- Ergebnis (`ExtractionResult.to_json()`, für `Tournament.extraction`): Werte, `additional_dates`, **Fundstelle je Feld** (`sources`),
  `warnings`, `has_text`.
- ✅ Testbasis: echte Ausschreibungen in `docs/Beispiele/` (siehe 3.1). Sie sind als automatisierter Regressionstest hinterlegt.
  Der Test wird übersprungen, wenn `docs/` fehlt (z. B. im Docker-Image). **Neue Beispiele:** PDF ablegen, erwartete Werte in
  `EXPECTED` in `tests.py` und in die Tabelle 3.1 eintragen.

### 3.1 Erkenntnisse aus den Beispiel-Ausschreibungen

Alle 10 PDFs haben eine Textebene, sind also ohne OCR lesbar. Die Werte unten sind die **erwarteten Testergebnisse**. Alle 10 werden
von der Version vom 13.12.2026 vollständig richtig erkannt.

| Datei | Typ | Termin | Ort | Meldeschluss |
|---|---|---|---|---|
| `2027_LM-Halle_Ausschreibung_v2.pdf` | WSV Landesmeisterschaft Halle | 23.–24.01.2027 | WeilerSportZentrum – In der Röte – 71093 Weil im Schönbuch | 13.12.2026 |
| `dyuf4ytgt8hk2yhk8nunyn2losxka5um.pdf` | Kreismeisterschaft Breisgau (SBSV, **nicht WSV**) | 13.12.2026 | Sporthalle II, Schwarzwaldstraße 12A, 79379 Müllheim | 02.12.2026 |
| `nbdspd0utpnj7jpozruiaqkwdbccnlnw.pdf` | Kreismeisterschaft Öhringen (WSV) | 06.12.2026 | Alte Turnhalle, Öhringer Str.. 74632 Neuenstein | 22.11.2026, 18 Uhr |
| `2027_Kreis_Halle_Ausschreibung.pdf` | Kreismeisterschaft Stuttgart Halle | 29.11.2026 | Fanny-Leicht-Halle, Fanny-Leicht-Str. 33, 70563 Stuttgart-Vaihingen | 23.11.2026 |
| `Ausschreibung LLA.pdf` / `LLC.pdf` | Einladung Landesliga A / C Halle (Brief), `LIGA` | 22.11.2026–21.02.2027 / 21.11.2026–20.02.2027 (2 Wettkampftage) | Franz-Baum-Halle, Franz-Baumweg, 73642 Welzheim | 27.10.2026 |
| `Ausschreibung Landesligen Stuttgart im Freien.pdf` | Ausschreibung Landesligen A–C im Freien | 18.–19.07.2026 | Bogenplatz des BSC Schömberg, Kapfenhardter Str. 53, 75328 Schömberg-Langenbrand | 01.06.2026 |
| `Ausschreibung-Vereinsmeisterschaften-Halle-2027.pdf` | Vereinsmeisterschaft Halle (Zeitraum) | 04.10.–20.11.2026 („ab sofort bis zum“) | Sporthalle Anne-Frank-Gemeinschaftsschule, Hechingerstr. 73, Stuttgart-Möhringen | 20.11.2026 |
| `Ausschreibung-Vereinsmeisterschaften2026 imFreien.pdf` | Vereinsmeisterschaft im Freien (Zeitraum) | 19.04.–11.05.2026 („ab sofort bis zum“) | Logauweg 21, Stuttgart-Fasanenhof | 11.05.2026 |
| `Ausschreibung_Nacht_der_langen_Pfeile.pdf` | Freies Turnier (Flyer), Wettkampf nicht erkennbar | 05.–06.03.2027 (über Nacht) | Bogenhalle der SGi Welzheim, Welzheim, Franz-Baum-Weg | 14.02.2027 |

**Was die Beispiele zeigen:**

| Beobachtung | Beispiel | Folgerung für die Regeln |
|---|---|---|
| Nur ein Teil der Dokumente hat die Form „Schlüsselwort: Wert“ | Breisgau, Nacht, Vereinsmeisterschaften | Schlüsselwort-Suche allein reicht nicht |
| Termin und Ort stehen ohne Schlüsselwort in einer Zeile unter dem Titel | LM: `am 23.-24. Januar 2027 im WeilerSportZentrum – … – 71093 Weil im Schönbuch`; Öhringen: `06.Dezember 2026 in der Alten Turnhalle Neuenstein` | Fallback: erste Zeile mit Datum im Kopfbereich (erste 15 Zeilen), die kein Ausstellungsdatum ist. Text nach `im`/`in der` = Ort |
| **Nummerierte Abschnitte**, Schlüsselwort teils **ohne Doppelpunkt** | Kreis Stuttgart: `1. Termin Sonntag, 29.11.2026 (1 Durchgang)`, `8. Meldeschluss: Mo, 23.11.2026` | Nummerierung `\d+.` vor dem Schlüsselwort überspringen; Doppelpunkt bei Termin/Meldeschluss optional |
| **Ort über mehrere Zeilen** | Kreis Stuttgart: `Ort: Fanny-Leicht-Halle` ↵ `Fanny-Leicht-Str. 33` ↵ `70563 Stuttgart-Vaihingen`; Nacht/VM: Zeile endet mit Komma | Folgezeilen anhängen, solange noch keine PLZ gefunden ist und die Zeile mit `,`/`-` endet oder die nächste wie Straße/PLZ aussieht. Stopp bei neuem Abschnitt („Wort:“) |
| **Ort ohne PLZ** | VM: `Hechingerstr. 73, Stuttgart-Möhringen`, `Logauweg 21, Stuttgart-Fasanenhof` | PLZ ist kein Muss, wenn ein Schlüsselwort den Ort einleitet |
| **Ort im Fließtext** | Landesligen: `Die Wettkämpfe finden auf dem Bogenplatz …, 75328 Schömberg-` ↵ `Langenbrand, statt.` | Muster `finden … statt` mit PLZ, über Zeilenumbruch mit Trennstrich |
| **Ort in der Zeile unter dem Termin** | LLA: `1. Wettkampftag: …` ↵ `In der Franz-Baum-Halle, Franz-Baumweg, 73642 Welzheim` | Nach der Terminzeile bis zu 2 Folgezeilen nach einer PLZ-Zeile durchsuchen |
| **PLZ im Briefkopf** ist nicht der Ort | `70565 Stuttgart` (Kreisbogenreferent), `70191 Stuttgart` (Ligaleiter), `70565 Stuttgart (Fasanenhof)` | **Keine** allgemeine PLZ-Suche im ganzen Dokument; PLZ nur im Zusammenhang mit Ort-Schlüsselwort, Terminzeile oder „finden … statt“ |
| **„Meldeschluss“** ist der häufigste Begriff, aber nicht überall | auch `Meldeschluß`, `Anmeldeschluss`, `Abgabe-Deadline`; in Liga-Briefen fehlt er ganz | Schreibweisen mit ß, Vorsilbe mit Bindestrich erlauben |
| **Meldeschluss im Satz** | `Bitte melde Deine Mannschaftschützen namentlich bis spätestens 27. Oktober 2026`, `Die Vereine melden … bis spätestens Dienstag, den 01.06.2026` | Fallback: Datum direkt nach `bis [spätestens/zum] [Wochentag,] [den]` und „meld…“ in derselben oder vorigen Zeile |
| **Termin über Zeilenumbruch** | Nacht: `Termin: Freitag, 05.03.2027, 21:00 Uhr bis Samstag,` ↵ `06.03.2027, 09:00 Uhr` | Endet die Zeile nach dem Datum mit `bis …`, Folgezeile anhängen |
| **Terminliste** unter `Termine:` | Landesligen: `8. Termine: (…)` ↵ je Liga eine Zeile mit Datum | Folgezeilen mit Datum einsammeln; Stopp bei Zeile mit „meld/frist/schluss“ |
| **Getrennte Wettkampftage** | LLA: `1. Wettkampftag … 22.11.2026`, `2. Wettkampftag … 21.02.2027` | Alle Tage kommen nach `additional_dates`. Bei `LIGA`: Termin = erster bis letzter Tag. Sonst bei mehr als 3 Tagen Abstand: nur der erste Tag + Warnung |
| **Zeitraum statt Termin** | Vereinsmeisterschaft: `Termin: ab sofort bis zum 20.11.2026` | „ab sofort“: Beginn = Ausstellungsdatum, Ende = Datum (Warnung) |
| Störende Datumsangaben | Ausstellungsdatum (`Bad Krozingen, 08.11.2026` auf jeder Seite, `Stuttgart, den 29. September 2026`, `den 04.10.26`), `Stichtag: 30.09.2026`, `vom 29.09.2026`, **`Vorschießtermin`**, Klammern `(Schüler evtl. 12.12.2026)` | Ausstellungsdatum = „Ort, [den] Datum“ am Zeilenende (nicht nach Wochentag). Schlüsselwort nur als ganzes Wort am Zeilenanfang. Klammern entfernen |
| Wörter kleben zusammen | `in der Halleam 23.-24.` | Datumssuche nicht an Wortgrenzen vor dem Datum festmachen |
| **Gespiegelter Text** aus gedrehten Tabellen | VM-PDFs: Anhang WSV-Jahrgangstabelle ergibt `6202.01.1`, `nefutssgnagrhaJ` | Kein Problem: wird von den Mustern nicht erkannt. Titel/Wettkampf nur aus dem Kopfbereich |
| Turniername steht in den ersten Zeilen, teils in zwei Zeilen oder in Großbuchstaben | `Ausschreibung Vereinsmeisterschaft` ↵ `Bogen Halle Sportjahr 2027`; `KREISMEISTERSCHAFT 2027` | Zeile mit Meisterschaft/Turnier/Cup/Pokal/Liga, „Ausschreibung“ entfernen; ohne Jahr die Folgezeile anhängen; Großschrift normalisieren. Ausgeschlossen: nummerierte Zeilen, Anreden („An alle“, „Hallo“), Sätze > 10 Wörter, Zeilen mit E-Mail/URL |
| **Kein Titel im Text** | Flyer „Nacht der langen Pfeile“, Landesligen-Rundschreiben | Fallback: **Dateiname** ohne „Ausschreibung“/Versionsnummer, außer er ist eine Zufalls-ID (`dyuf4ytg…`) |
| **Startgeld ist je Klasse verschieden** | LM: 4 €/25 €/28 €; Breisgau: je Altersklasse; Kreis Stuttgart: 2,50/8,00 €; Liga: je Mannschaft | Startgeld in Version 1 **nicht** vorbelegen |
| Klassentabellen enthalten **Klassennummern** (`Nr.`-Spalte: 30, 230, 24/25 …) | LM, Öhringen | 💡 Idee für Version 2: angebotene Klassen automatisch erkennen |
| Wettkampf steht im Titel oder Kopfbereich | „WA Bogen in der Halle“, „Bogen-WA Hallenrunde“, „Recurve Halle“, „Bogen im Freien“ | Wettkampf wird vorbelegt. Kein Treffer (Nacht: „Bogenhalle“) → leer lassen |
| **Liga-Wettkämpfe** und **Vereinsmeisterschaften** sind ebenfalls Turniere (✅ 2026-12-13) | LLA/LLC: zwei Wettkampftage; VM: Zeitraum mit Schießen im Training | Turnierart wird vorbelegt (`kind`: „…liga“/„Landesligen“ → `LIGA`, „Vereinsmeisterschaft“ → `VEREINSMEISTERSCHAFT`). Bei `LIGA` ist der Termin der Bereich erster bis letzter Wettkampftag (eine Saison = ein Turnier), ohne Warnung |

**Regel-Reihenfolge je Feld (umgesetzt):**
1. Termin: Schlüsselwort (mit Folgezeilen/Bereich) → sonst erstes Datum im Kopfbereich, das kein Ausstellungsdatum ist und nicht in einer Melde-/Stichtag-/„vom“-Zeile steht
2. Meldeschluss: Schlüsselwort → sonst Satzmuster „melden … bis spätestens Datum“
3. Ort: Schlüsselwort (mehrzeilig) → „finden … statt“ mit PLZ → Text nach `im`/`in der` in der Terminzeile bzw. PLZ-Zeile darunter
4. Titel: Kopfzeile mit Turnierbegriff → Dateiname
5. Plausibilitätsprüfung, sonst Feld leer lassen
- Das Ergebnis wird immer als **Vorschlag** angezeigt und vom Sportleiter bestätigt. Zu jedem vorbelegten Feld wird die Fundstelle
  (Textzeile, `sources`) angezeigt, damit der Sportleiter schnell prüfen kann. Warnungen werden mit angezeigt.
- Später möglich: KI-gestützte Extraktion als zusätzliche Option. Die Schnittstelle bleibt dabei gleich („PDF rein, Feldvorschläge raus“).
- Die Auswertung läuft synchron beim Upload (wenige Sekunden). Ein Task-Queue-System ist vorerst nicht nötig.
- Speicherung der PDFs: Django `FileField` / `MEDIA_ROOT`. Im Docker-Betrieb braucht `MEDIA_ROOT` ein Volume.
- ✅ `/media/` liefert **nur Vereinslogos** (`verein_logos/`). Ausschreibungen und Schießzettel gibt es nur über die API mit Rechteprüfung.
- Upload-Prüfung: nur `application/pdf`, Größenlimit (z. B. 10 MB), Auslieferung nur über einen geprüften Endpoint

## 4. Datenmodell ✅

Siehe **[02a-datenmodell.md](02a-datenmodell.md)**.

## 5. Offene technische Fragen ❓

- **E-Mail-Versand in Produktion:** SMTP-Zugang (Vereins-Mailserver oder Dienst). Die Zustellbarkeit ist wichtig, weil der Login davon abhängt (SPF/DKIM).
- ✅ **Öffentliche Endpunkte:** Ergebnisse ohne Login. Eigene Schemas mit reduzierten Feldern (keine Mitgliedsnr., kein Jahrgang, keine E-Mail),
  nur für Turniere mit freigegebenen Ergebnissen. Frontend-Route ohne Auth-Guard (z. B. `/turniere/{id}/ergebnisse`).
- ✅ **KI für die PDF-Auswertung:** entfällt in Version 1 (regelbasiert, siehe 3.). Ein LLM-Anbieter wird erst relevant, wenn später eine KI-Option dazukommt.
- **Produktionsdatenbank:** PostgreSQL empfohlen. `settings.py` unterstützt bisher nur SQLite (Pfad über `DB_PATH`)
- **Hosting:** Wo läuft das System?
- **Datenschutz (DSGVO):** Geburtsjahr und Name der Teilnehmer, Veröffentlichung von Ergebnislisten, Löschfristen
