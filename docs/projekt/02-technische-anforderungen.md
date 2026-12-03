# Technische Anforderungen

> Stand: 2026-12-03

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
- Umsetzung: Der bestehende MFA-Ablauf wird erweitert. `POST /api/auth/login` legt die `MFAChallenge` an und verschickt statt des
  6-stelligen PIN einen Link mit Token. Der Link öffnet eine Frontend-Seite, die `POST /api/auth/mfa/verify` aufruft.
  💡 Der Link sollte nur in dem Browser gelten, in dem das Passwort eingegeben wurde (Bindung an das `mfa_token` aus Schritt 1).
  Sonst könnte jemand, der nur die Mail abfängt, die Sitzung übernehmen.
- ❓ Bleiben TOTP und PIN als Alternative für Admins erhalten? Vorschlag: ja, TOTP optional. Der Link ersetzt den E-Mail-PIN.

**Sicherheit:**
- Rate-Limit für das Anfordern von Links (je E-Mail und je IP)
- Gleiche Antwort, egal ob die E-Mail bekannt ist (keine Rückschlüsse auf vorhandene Adressen)
- Link nur einmal verwendbar, kurze Gültigkeit, HTTPS
- Mail-Scanner, die Links vorab aufrufen, dürfen das Token nicht verbrauchen: Der Link öffnet eine Seite, das Token wird erst per Klick/POST eingelöst.

## 2b. Excel-Export ✅

- ✅ Bibliothek: `openpyxl` (`.xlsx`), reine Datentabelle ohne Formatierung/Vorlage
- Download-Endpoints je Turnier: `GET /api/tournaments/{id}/export/participants`, `…/export/results`
- Zugriff nur für den Sportleiter des Ausrichters / den Ergebniserfasser

## 3. PDF-Auswertung der Ausschreibung

Ziel: Aus dem hochgeladenen PDF Datum, Anmeldefrist, Ort usw. vorbelegen (fachlich siehe 01, Abschnitt 3.2).

✅ Version 1: **regelbasiert, ohne KI**, keine externen Dienste.

1. **Textextraktion:** `pdfplumber` (liefert Text zeilenweise, auch aus Tabellen). Gescannte Bild-PDFs ohne Textebene
   werden erkannt („kein Text gefunden“) → manuelle Eingabe. Keine OCR in Version 1.
2. **Schlüsselbegriff-Suche:** Text normalisieren (Zeilen, Leerzeichen, Groß-/Kleinschreibung). Je Feld wird eine Liste von
   Schlüsselbegriffen gesucht, der Wert steht dahinter (gleiche Zeile nach `:` oder in der Folgezeile):

   | Feld | Schlüsselbegriffe (erweiterbar) | Wert-Erkennung |
   |---|---|---|
   | Termin | Termin, Datum, Wettkampftag, Turniertag, am | Datum(sbereich) |
   | Anmeldeschluss | Anmeldeschluss, Meldeschluss, Meldefrist, Anmeldefrist, Deadline, Anmeldung bis, Meldungen bis | Datum |
   | Ort | Ort, Austragungsort, Wettkampfstätte, Sportstätte, Veranstaltungsort, Halle, Adresse | Rest der Zeile / Folgezeile(n) |
   | Startgeld 💡 | Startgeld, Meldegeld, Gebühr | Betrag mit €/EUR |

3. **Datumserkennung (deutsche Formate):** `15.11.2026`, `15.11.26`, `15. November 2026`, `Sa., 15.11.2026`,
   Bereiche `15.–16.11.2026` / `15. und 16. November 2026`. Fehlt das Jahr, wird es aus dem Kontext ergänzt.
4. **Plausibilität:** Anmeldeschluss liegt vor dem Termin. Findet sich kein Treffer, bleibt das Feld leer (nicht raten).

- Die Schlüsselbegriffe liegen als Konfiguration vor (Python-Konstante oder DB-Tabelle), damit sie sich ohne Code-Logik-Änderung erweitern lassen.
- ✅ Testbasis: echte Ausschreibungen in `docs/Beispiele/` (siehe 3.1). Sie werden später als automatisierte Tests verwendet.

### 3.1 Erkenntnisse aus den Beispiel-Ausschreibungen

Alle drei PDFs haben eine Textebene, sind also ohne OCR lesbar. Alle drei sind WA-Halle-Meisterschaften für das Sportjahr 2027.

| Datei | Typ | Termin | Ort | Meldeschluss |
|---|---|---|---|---|
| `2027_LM-Halle_Ausschreibung_v2.pdf` | WSV Landesmeisterschaft | 23.–24.01.2027 | WeilerSportZentrum, In der Röte, 71093 Weil im Schönbuch | 13.12.2026 |
| `dyuf4ytgt8hk2yhk8nunyn2losxka5um.pdf` | Kreismeisterschaft Breisgau (SBSV, **nicht WSV**) | 13.12.2026 | Sporthalle II, Schwarzwaldstraße 12A, 79379 Müllheim | 02.12.2026 |
| `nbdspd0utpnj7jpozruiaqkwdbccnlnw.pdf` | Kreismeisterschaft Öhringen (WSV) | 06.12.2026 | Alte Turnhalle, Öhringer Str., 74632 Neuenstein | 22.11.2026 (18 Uhr) |

Diese Werte sind die **erwarteten Testergebnisse**.

**Was die Beispiele zeigen:**

| Beobachtung | Beispiel | Folgerung für die Regeln |
|---|---|---|
| Nur ein Dokument hat die Form „Schlüsselwort: Wert“ | Breisgau: `Termin:`, `Ort:`, `Meldeschluss:` | Schlüsselwort-Suche allein reicht nicht |
| Termin und Ort stehen ohne Schlüsselwort in einer Zeile unter dem Titel | LM: `am 23.-24. Januar 2027 im WeilerSportZentrum – … – 71093 Weil im Schönbuch`; Öhringen: `06.Dezember 2026 in der Alten Turnhalle Neuenstein` | Zweite Regel: erste Zeile mit Datum im Kopfbereich (vor dem Meldeschluss) = Termin. Text nach `im`/`in der` = Ort |
| Ort am zuverlässigsten über **Postleitzahl** erkennbar | `71093 Weil im Schönbuch`, `79379 Müllheim`, `74632 Neuenstein` | Regel: Zeile mit `\b\d{5}\s+[A-ZÄÖÜ]…`. Liegt der erste Treffer nahe am Termin, ist das der Ort |
| „Meldeschluss“ ist in allen drei vorhanden | `Meldeschluss: Sonntag, 13. Dezember 2026` / `02.12.2026` / `22.November 2026 um 18 Uhr` | Bestes Schlüsselwort. Wochentag davor und Uhrzeit dahinter tolerieren |
| Datumsformate gemischt, teils ohne Leerzeichen | `23.-24. Januar 2027`, `06.Dezember 2026`, `13.12.2026` | Parser für Monatsnamen + Zahlenformat, Bereiche, fehlende Leerzeichen |
| Störende Datumsangaben | Ausstellungsdatum in Kopf-/Fußzeile (`Bad Krozingen, 08.11.2026` auf jeder Seite), Unterschrift (`Unterreichenbach, 20. November 2026`), `Stichtag: 30.09.2026`, **`Vorschießtermin`** (enthält „termin“!) | Schlüsselwörter nur als **ganzes Wort** am Zeilenanfang. Muster „Ort, Datum“ ignorieren. Plausibilität: Meldeschluss < Termin, Termin nach Ausstellungsdatum |
| Wörter kleben zusammen | `in der Halleam 23.-24.` | Datumssuche nicht an Wortgrenzen vor dem Datum festmachen |
| Turniername steht in den ersten Zeilen nach „Ausschreibung“ | `Württembergische Meisterschaften 2027 -WA Bogen in der Halle`, `Kreismeisterschaft Bogen WA Halle 2027` | Titel = erste Zeile mit Meisterschaft/Turnier/Cup/Pokal, sonst Zeile nach „Ausschreibung“ |
| **Startgeld ist je Klasse verschieden** | LM: 4 €/25 €/28 €; Breisgau: je Altersklasse; Öhringen: einheitlich 10 € | Startgeld in Version 1 **nicht** vorbelegen |
| Klassentabellen enthalten **Klassennummern** (`Nr.`-Spalte: 30, 230, 24/25 …) | LM, Öhringen | 💡 Idee für Version 2: angebotene Klassen automatisch erkennen |
| Wettkampf steht im Titel | „WA Bogen in der Halle“, „WA Halle“ | 💡 Wettkampf lässt sich leicht vorbelegen (Halle/WA im Freien/Feldbogen/3D) |

**Angepasste Regel-Reihenfolge je Feld:**
1. Schlüsselwort am Zeilenanfang (`Termin:`, `Ort:`, `Meldeschluss:` …)
2. Fallback Termin: erstes Datum im Kopfbereich (erste ~15 Zeilen), das kein Ausstellungsdatum ist
3. Fallback Ort: Zeile mit PLZ + Ort in der Nähe des Termins, bzw. Text nach `im`/`in der` in der Terminzeile
4. Plausibilitätsprüfung, sonst Feld leer lassen
- Das Ergebnis wird immer als **Vorschlag** angezeigt und vom Sportleiter bestätigt. 💡 Zu jedem vorbelegten Feld wird die Fundstelle
  (Textzeile) angezeigt, damit der Sportleiter schnell prüfen kann.
- Später möglich: KI-gestützte Extraktion als zusätzliche Option. Die Schnittstelle bleibt dabei gleich („PDF rein, Feldvorschläge raus“).
- Die Auswertung läuft synchron beim Upload (wenige Sekunden). Ein Task-Queue-System ist vorerst nicht nötig.
- Speicherung der PDFs: Django `FileField` / `MEDIA_ROOT`. Im Docker-Betrieb braucht `MEDIA_ROOT` ein Volume.
- Upload-Prüfung: nur `application/pdf`, Größenlimit (z. B. 10 MB), Auslieferung nur über einen geprüften Endpoint

## 4. Datenmodell ✅

Siehe **[02a-datenmodell.md](02a-datenmodell.md)**.

## 5. Offene technische Fragen ❓

- **E-Mail-Versand in Produktion:** SMTP-Zugang (Vereins-Mailserver oder Dienst). Die Zustellbarkeit ist wichtig, weil der Login davon abhängt (SPF/DKIM).
- ✅ **Öffentliche Endpunkte:** Ergebnisse ohne Login. Eigene Schemas mit reduzierten Feldern (keine Mitgliedsnr., kein Jahrgang, keine E-Mail),
  nur für Turniere mit freigegebenen Ergebnissen. Frontend-Route ohne Auth-Guard (z. B. `/turniere/{id}/ergebnisse`).
- ✅ **KI für die PDF-Auswertung:** entfällt in Version 1 (regelbasiert, siehe 3.). Ein LLM-Anbieter wird erst relevant, wenn später eine KI-Option dazukommt.
- **Produktionsdatenbank:** PostgreSQL empfohlen
- **Hosting:** Wo läuft das System?
- **Datenschutz (DSGVO):** Geburtsjahr und Name der Teilnehmer, Veröffentlichung von Ergebnislisten, Löschfristen
