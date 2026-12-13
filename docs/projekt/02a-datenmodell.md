# Datenmodell (Version 1)

> Stand: 2026-12-13. Ersetzt den Entwurf in `02-technische-anforderungen.md`, Abschnitt 4.
> Feldnamen im Code englisch, Beschriftungen in der Oberfläche über i18n.

## 1. Überblick

```mermaid
erDiagram
    Region ||--o{ Region : "übergeordnet"
    Region ||--o{ Verein : ""
    User }o--o{ Verein : "mitarbeiter (Sportleiter)"
    Verein ||--o{ VereinsEinladung : ""
    Verein ||--o{ Tournament : "richtet aus"

    Verein ||--o{ ClassTemplate : "Vorlagen"
    Verein ||--o{ MailText : ""

    Discipline ||--o{ CompetitionClass : ""
    AgeClass ||--o{ CompetitionClass : ""
    CompetitionClass ||--o{ ClassSetup : "Entfernung/Auflage"
    Discipline ||--o{ CompetitionRule : ""

    Federation ||--o{ Archer : ""
    Registrant ||--o{ ArcherContact : "Meine Schützen"
    Archer ||--o{ ArcherContact : ""

    Tournament ||--o{ TournamentClass : "eigene Klassen"
    Tournament ||--o{ TournamentAffiliation : ""
    Tournament ||--o{ TournamentFee : ""
    Tournament ||--o{ MailText : ""
    Tournament ||--o{ Registration : ""
    TournamentClass ||--o{ Registration : ""
    Archer ||--o{ Registration : ""
    Discipline ||--o{ Registration : ""
    CompetitionClass ||--o{ Registration : ""
    Registrant ||--o{ Registration : "gemeldet von"
    Registration ||--o| Result : ""

    Registrant ||--o{ MagicLinkToken : ""
```

## 2. Django-Apps

| App | Modelle | Zweck |
|---|---|---|
| `accounts` (vorhanden) | `MFAChallenge`, `MFAConfig` | Login Sportleiter/Admin: Passwort + PIN/TOTP (Link geplant) |
| `vereinsverwaltung` ✅ umgesetzt | `Region`, `Verein`, `VereinsEinladung` | Mandanten (ausrichtende Vereine), Sportleiter-Rolle (aus Bennu übernommen) |
| `masterdata` ✅ umgesetzt | `Federation`, `Discipline`, `AgeClass`, `CompetitionClass`, `ClassSetup`, `CompetitionRule` | Stammdaten, altersbasiert, unabhängig vom Sportjahr |
| `tournaments` ✅ umgesetzt | `Tournament`, `TournamentClass`, `ClassTemplate`, `TournamentAffiliation`, `TournamentFee` | Turnier, Ausschreibungs-PDF, Vorbelegung |
| `registrations` ✅ umgesetzt | `Registrant`, `MagicLinkToken`, `Archer`, `ArcherContact`, `Registration`, `MailText` | Melder-Login, Schützen, Anmeldungen |
| `results` ✅ umgesetzt | `Result` | Ergebniserfassung, Rangliste, Exporte |

## 3. Modelle

### 3.1 Mandanten und Rollen (`vereinsverwaltung`) ✅ umgesetzt

Übernommen aus dem Liga-Programm Bennu (Entscheidung 2026-12-03). Ersetzt die früheren Entwürfe `Club`/`ClubMembership`.

**Region**: Verbandshierarchie (z. B. DSB → Württemberg → Bezirk). Vereine hängen nur an Regionen ohne Unterregion.

| Feld | Typ | Hinweis |
|---|---|---|
| region_name | Char(100) | |
| region_kuerzel | Char | Teil der Vereinskennung |
| region_typ | Char | z. B. Bundesverband, Landesverband, Bezirk |
| region_uebergeordnet | FK Region null | Hierarchie; `get_volles_kuerzel()` mit Zyklusschutz |

**Verein**: ein Verein, der das System nutzt, also Turniere ausrichtet.

| Feld | Typ | Hinweis |
|---|---|---|
| name | Char(50) | |
| identifier | Char(20), UNIQUE | volles Regionskürzel + Vereinsnummer, z. B. `WTST0815` |
| region | FK Region (PROTECT) | nur unterste Ebene |
| website, email, description, gegruendet | optional | Beschreibung wird mit nh3 bereinigt |
| logo | Image | Upload wird mit Pillow geprüft, als WebP gespeichert, max. 1000 px |
| mitarbeiter | M2M User (`zugeordnete_vereine`) | die Sportleiter des Vereins |

Permission `vereinsverwaltung.manage_own_verein` kennzeichnet Sportleiter (Gruppe „Sportleiter“, angelegt durch `seed_roles`).

**VereinsEinladung**: Einladung einer E-Mail-Adresse als Sportleiter, Token (UUID), 7 Tage gültig.

> Der **Verein eines Teilnehmers** ist **kein** `Verein`-Datensatz: Schützen kommen auch aus Vereinen, die das System nicht nutzen,
> und aus anderen Landesverbänden. Er wird als Text am Schützen gespeichert (siehe 3.4).

### 3.2 Stammdaten (`masterdata`)

**Federation**: Landesverband.

| Feld | Typ | Hinweis |
|---|---|---|
| code | Char(10), unique | `WSV`, `SBSV`, … |
| name | Char(100) | |
| member_no_pattern | Char(100) | Regex. WSV: `^\d{12,16}$`. Standard: `^[0-9A-Za-z]{4,20}$` |
| member_no_hint | Char | ✅ Hinweistext im Formular |
| is_default | Bool | WSV = vorausgewählt im Formular |
| sort_order | SmallInt | ✅ |

**Discipline**: Disziplin = Bogenart.

| Feld | Typ | Hinweis |
|---|---|---|
| code | Char(2), unique | `RB`, `CB`, `BB`, `LB`, `TB` |
| name | Char(50) | Recurve, Compound, … |
| sort_order | SmallInt | |

**Sportjahr** ✅ (2026-12-13): **kein eigenes Modell**. Das Sportjahr N beginnt am 1. Oktober N−1 (`SPORT_YEAR_START_MONTH = 10`)
und wird mit `masterdata.models.sport_year_for(datum)` berechnet. Beispiel: 15.11.2026 → 2027, 19.07.2026 → 2026.

**AgeClass** ✅: Altersklasse, **unabhängig vom Sportjahr** über das Alter definiert. Die Jahrgänge werden je Sportjahr berechnet:
Alter = Sportjahr − Geburtsjahr, `birth_years(sport_year)`. Referenz ist das **Sportjahr des Turniers**.

| Feld | Typ | Hinweis |
|---|---|---|
| code | Char(20), unique | `SCHUELER_C`, `SCHUELER_B`, `SCHUELER_A`, `JUGEND`, `JUNIOREN`, `HERREN_DAMEN`, `MASTER`, `SENIOREN` |
| name / name_m / name_w | Char(50) | „Herren/Damen“ / „Herren“ / „Damen“ |
| min_age / max_age | SmallInt / SmallInt null | Schüler C 0–10, B 11–12, A 13–14, Jugend 15–17, Junioren 18–20, Herren/Damen 21–49, Master 50–65, Senioren ab 66 (max = null) |
| strength | SmallInt | Leistungsstärke für die Höhermeldung: Herren/Damen = 3, Master = 2, Senioren = 1, Junioren = 1, Jugend/Schüler = 0 |
| promotable | Bool | true nur für Junioren, Master, Senioren |
| is_youth | Bool | Gebührengruppe „Jugend“ (Schüler, Jugend, Junioren), siehe 01, 3.3.2 |
| sort_order | SmallInt | |

**CompetitionClass** ✅: Wettkampfklasse = Disziplin × Altersklasse × Geschlecht, ebenfalls ohne Sportjahr.

| Feld | Typ | Hinweis |
|---|---|---|
| number | SmallInt, unique | Klassennummer (10, 11, 130, 222 …) |
| name | Char(100) | „Recurve Herren“ |
| discipline | FK Discipline | |
| age_class | FK AgeClass | |
| gender | Choice `M`, `W` oder leer | leer = gemeinsame m/w-Wertung (z. B. CB Jugend 130) |

- ✅ Die Stammdaten (5 Disziplinen, 8 Altersklassen, 56 Klassen) werden per Data-Migration `masterdata/0002_seed_wsv_classes` aus
  `01a-wettkampfklassen-2027.md` geladen. Pflege im Django-Admin. Ändert der Verband Altersgrenzen oder Klassen, werden sie dort angepasst.
  ✅ Klassen haben **keine Gültigkeit** (2026-12-13, Vorgabe Auftraggeber): Alle Klassen gelten in jedem Sportjahr.
- Fehlt eine Kombination (z. B. Compound Schüler C), ist in dieser Disziplin **keine Anmeldung möglich**.
- `Federation` ✅ umgesetzt (siehe oben).

**ClassSetup** ✅ (2026-12-13): Entfernung und Auflage bzw. Pflock je Klasse und Wettkampf (WSV-Tabelle, Spalten 6.1x Freien,
6.2x Halle, 6.3x/6.4x Feld, 6.6x 3D). Data-Migration `masterdata/0007_seed_class_setups`.

| Feld | Typ | Hinweis |
|---|---|---|
| competition_class | FK CompetitionClass | |
| competition_type | Choice wie `Tournament.competition_type` | UNIQUE(competition_class, competition_type) |
| distance_m | SmallInt null | bei Bereichen (Feld/3D) die größte Entfernung, für die Sortierung |
| distance_label | Char | „18 m“, „5–40 m“ |
| face | Char | „122 cm“, „80er Spot“, „Spots“ (Halle/Freien) |
| peg | Char | „gelb“, „blau“, „rot“ (Feld/3D) |
| merged_into | Char | „bXXX“: „10/11“ = bei 10 (m) bzw. 11 (w) gewertet, schießt wie diese |
| championship, arrows, team | Char | ✅ nur Anzeige (Klassentabelle): „bis Meisterschaft“ (LM, DM, LM/DM, DM m/w), Pfeile („2x 36“), Mannschaft (M, gem. M, M*, b10+11). Data-Migration `0009` |
| face_option | Char | „wahlweise Vegas-Spot“ (im PDF „40 cm *“) |

**CompetitionRule** ✅: Regelwerksverweis je Disziplin und Wettkampf (Spaltenkopf im PDF, z. B. „6.10.“, „RP (6.17.)“),
UNIQUE(discipline, competition_type).

- `shooting_setup(class, competition_type, gender)` löst Zusammenlegungen auf. Fehlt ein Eintrag (z. B. Traditioneller Bogen in der
  Halle), gibt es keine Angabe.
- API (öffentlich, nur lesen): `GET /api/masterdata/sport-year?date=`, `/disciplines`, `/age-classes?sport_year=`, `/classes?sport_year=&competition_type=`,
  `/class-table?sport_year=` (Klassentabelle wie das PDF; m/w-Jugendklassen mit gleichen Angaben in einer Zeile).

### 3.3 Turnier (`tournaments`)

**Tournament**

| Feld | Typ | Hinweis |
|---|---|---|
| verein | FK Verein | Ausrichter, bestimmt die Rechte |
| title | Char(200) | |
| kind | Choice: `TURNIER`, `LIGA`, `VEREINSMEISTERSCHAFT`, Standard `TURNIER` | Turnierart (2026-12-13). `LIGA`: Anmeldung = Interessenbekundung, keine Ergebniserfassung. `VEREINSMEISTERSCHAFT`: Ergebnis = Freigabe zur Weitermeldung |
| forwarding_enabled | Bool, Standard false (true bei `VEREINSMEISTERSCHAFT`) | Weitermeldung möglich, zeigt das Häkchen bei der Anmeldung |
| forwarding_target | Char(100), optional | Ziel der Weitermeldung, z. B. „Kreismeisterschaft Halle 2027“ |
| competition_type | Choice: `HALLE`, `WA_FREIEN`, `FELD`, `3D` | Wettkampf |
| date_from / date_to | Date / Date | date_to = date_from bei eintägigen Turnieren; Liga: erster bis letzter Wettkampftag; Vereinsmeisterschaft: Zeitraum |
| registration_deadline | Date | Meldeschluss, **immer ein ganzer Tag** (keine Uhrzeit). Anmeldung bis einschließlich dieses Tages (Ortszeit) |
| location | Text | Freitext inkl. Adresse |
| is_public | Bool, Standard true | ✅ öffentlich = Turnierliste und Kalender auf der Startseite; sonst nur über den Anmeldelink. Neue Vereinsmeisterschaften: false vorbelegt |
| sport_year | SmallInt | ✅ Referenz für die Klassenzuordnung. **Vorbelegt** aus `date_from` (`sport_year_for`), **editierbar** (höchstens ±1 Jahr Abweichung), leer = neu berechnen |
| announcement_pdf | File, optional | unter `MEDIA_ROOT/announcements/` |
| extraction | JSON | Vorbelegung aus dem PDF: Werte + Fundstellen, nur zur Nachvollziehbarkeit |
| allow_multiple_starts | Bool, Standard false | Fall B: dieselbe Person in mehreren Disziplinen |
| value1_label | Char(30), Standard „Ringe“ | |
| value1_type | Choice: `POINTS`, `TIME`, Standard `POINTS` | |
| value2_enabled | Bool, Standard false | |
| value2_label / value2_type | optional | |
| status | Choice | siehe Statusmodell |
| requires_document | Bool | ✅ Eingangsvoraussetzung Schießzettel (Foto/PDF) |
| document_hint | Char(300) | Hinweis für den Melder, welcher Nachweis verlangt ist |
| fee_enabled | Bool | ✅ Startgebühr nach Gebührentabelle. **Keine Bankdaten** (IBAN steht in der Ausschreibung) |
| fee_on_site | Bool | Gebühr vor Ort: Betrag wird angezeigt, ist aber **keine** Voraussetzung |
| deadline_processed_at | DateTime null | Ablehnungen zum Meldeschluss wurden durchgeführt (idempotent) |
| reminder_sent_at | DateTime null | Erinnerungsmail an die Sportleiter verschickt (einmalig) |
| created_by, created_at, updated_at | | |

`requires_fee` = `fee_enabled and not fee_on_site`; `has_requirements` = Schießzettel oder `requires_fee`.
Veröffentlichen ist nur mit vollständiger Gebührentabelle möglich (jede Kombination Klassengruppe × Zugehörigkeit).

**Wettkampfklassen je Turnier** ✅ (01, 3.4)
- `Tournament.excluded_classes`: M2M CompetitionClass, abgewählte WSV-Klassen (leer = alle zugelassen).
- **TournamentClass** (eigene Klasse im Turnier): tournament, name(100), base_classes M2M CompetitionClass, distance_label, face, peg,
  forwarding_allowed, sort_order; UNIQUE(tournament, name). Kopie der Vorlage, spätere Änderungen der Vorlage wirken nicht zurück.
- **ClassTemplate** (Vorlage je Verein): verein, gleiche Felder, UNIQUE(verein, name); wird beim Speichern eines Turniers per Name aktualisiert.
- `Tournament.class_options(cc)`: WSV-Klasse (falls nicht abgewählt) + eigene Klassen mit `cc` als Basisklasse; leer = keine Anmeldung.

**TournamentAffiliation** ✅: Zugehörigkeit, die der Melder wählt (z. B. „Kreismitglied“/„Extern“): tournament, name(60), sort_order,
UNIQUE(tournament, name). Ohne Zugehörigkeiten gilt ein Betrag je Klassengruppe.

**TournamentFee** ✅: tournament, class_group `JUGEND` (Schüler, Jugend, Junioren) / `ERWACHSENE`, affiliation FK null, amount Decimal(7,2),
UNIQUE(tournament, class_group, affiliation).

Statusmodell:

```
ENTWURF ──► VEROEFFENTLICHT ──► ERGEBNISSE_FREIGEGEBEN
   │              │
   └──────────────┴──► ABGESAGT
```
- `ENTWURF`: nur für die Sportleiter des Vereins sichtbar
- `VEROEFFENTLICHT`: in der Turnierliste sichtbar. Die **Anmeldung ist offen bis einschließlich `registration_deadline`** (`Tournament.deadline_passed()`) (berechnet, kein eigener Status).
- `ERGEBNISSE_FREIGEGEBEN`: Die Ergebnisliste ist öffentlich. Setzen und Zurücknehmen nur über `POST …/results/release` bzw. `…/results/withdraw`
  (zurück auf `VEROEFFENTLICHT`), nie über `PATCH` am Turnier.
- `ABGESAGT`: sichtbar mit Hinweis, keine Anmeldung

### 3.4 Melder, Schützen, Anmeldungen (`registrations`) ✅ umgesetzt

**Registrant**: der „Melder“, identifiziert nur über die E-Mail. Kein Django-`User`, kein Passwort.

| Feld | Typ | Hinweis |
|---|---|---|
| email | Email, unique | kleingeschrieben gespeichert |
| created_at, last_login_at | DateTime | |

**MagicLinkToken**: Anmeldelink für Melder.

| Feld | Typ | Hinweis |
|---|---|---|
| registrant | FK Registrant | |
| token_hash | Char(64), unique | SHA-256. Das Token selbst wird nie gespeichert |
| expires_at | DateTime | 30 min |
| used_at | DateTime null | einmalig verwendbar |
| created_at, request_ip | | für Rate-Limit |

> Sportleiter-Link (⚠️ noch nicht umgesetzt): Das vorhandene `accounts.MFAChallenge` wird um `METHOD_LINK` erweitert. Der Link enthält ein zweites,
> gehashtes Token und gilt nur zusammen mit dem `mfa_token` aus Schritt 1, also nur im selben Browser.

**Archer**: der Schütze.

| Feld | Typ | Hinweis |
|---|---|---|
| federation | FK Federation | |
| member_no | Char(20) | nur normalisiert gespeichert (ohne Leerzeichen/Punkte/Bindestriche) |
| last_name, first_name | Char(100) | |
| birth_year | SmallInt | **kein Geburtsdatum** |
| gender | Choice: `M`, `W` | |
| club_name | Char(200) | Verein des Schützen als Text |
| promotion_target | Choice null: `HERREN_DAMEN`, `MASTER` | Höhermeldung, siehe 4.2 |
| created_at, updated_at | | |
| | | **UNIQUE(federation, member_no)** |

**ArcherContact**: die Liste „Meine Schützen“ eines Melders.

| Feld | Typ | Hinweis |
|---|---|---|
| registrant | FK Registrant | |
| archer | FK Archer | |
| last_name, first_name, birth_year, gender, club_name | | ✅ **Angaben dieses Melders**. Ein Melder sieht nie die gespeicherten Daten eines anderen. Die Stammdaten am `Archer` stammen vom ersten Melder und werden nur geändert, solange kein anderer Melder den Schützen in seiner Liste hat |
| | | UNIQUE(registrant, archer) |

**Registration**: ein **Start**.

| Feld | Typ | Hinweis |
|---|---|---|
| tournament | FK Tournament | |
| archer | FK Archer | |
| discipline | FK Discipline | |
| competition_class | FK CompetitionClass | vom System ermittelt (WSV-Klasse, auch bei eigener Klasse; bestimmt die Gebührengruppe) |
| custom_class | FK TournamentClass null, PROTECT | gewählte eigene Klasse; Entfernung/Auflage dann von dort |
| is_promoted | Bool | Start aufgrund einer Höhermeldung |
| forwarding_requested | Bool, Standard false | **Weitermeldung** gewünscht (nur wenn `tournament.forwarding_enabled`) |
| snapshot_* | last_name, first_name, birth_year, gender, club_name | **Stand zum Zeitpunkt der Anmeldung**. Listen und Exporte bleiben korrekt, auch wenn sich die Stammdaten später ändern |
| registered_by | FK Registrant null | Melder |
| entered_by | FK User null | ✅ gesetzt bei Nachmeldung durch den Sportleiter: keine Eingangsvoraussetzungen, sofort bestätigt |
| publication_consent_at | DateTime | Häkchen „Veröffentlichung Start-/Ergebnisliste“ |
| status | Choice: `AKTIV`, `STORNIERT`, `ABGELEHNT` | `ABGELEHNT` = zum Meldeschluss abgelehnt (`rejection_reason`) |
| created_at, cancelled_at | | |
| reference_no | PositiveInt | ✅ Anmeldenummer, fortlaufend **je Turnier** (Anzeige `A-0042`), UNIQUE(tournament, reference_no) |
| confirmed_at | DateTime null | gesetzt = bestätigt (Mail „Finale Bestätigung“), leer = vorläufig. Ohne Voraussetzungen sofort gesetzt |
| affiliation / affiliation_name | FK TournamentAffiliation null / Char | Zugehörigkeit, Name als Snapshot |
| fee_amount | Decimal null | Gebühr als Snapshot |
| payment_confirmed_at / _by | DateTime / FK User | Zahlungseingang, manuell durch den Sportleiter |
| document, document_filename, document_uploaded_at | File | nur das aktuelle Dokument, `MEDIA_ROOT/documents/<uuid>`; Bilder als JPEG neu kodiert (ohne EXIF), PDF nur mit `%PDF-`, max. 10 MB; Auslieferung nur über die API |
| document_status | Choice: `OFFEN`, `AKZEPTIERT`, `ABGELEHNT` | Prüfstatus; neuer Upload setzt `OFFEN` |
| document_reject_reason, document_checked_at / _by | | Begründung geht per Mail an den Melder |
| | | **UNIQUE(tournament, archer, discipline) WHERE status = AKTIV** |

Verwendungszweck (`payment_purpose`): Turniertitel + Anmeldenummer. `payment_required` = Gebühr als Voraussetzung und Betrag > 0
(bei 0 € entfällt die Überweisung).

**MailText** ✅ (`registrations`): angepasster Mailtext an Melder. verein FK null **oder** tournament FK null (genau eines),
kind (`EINGANG_BESTAETIGT`, `EINGANG_VORLAEUFIG`, `BESTAETIGT`, `DOKUMENT_ABGELEHNT`, `ABGELEHNT`, `STORNIERT`), subject(200), intro, outro,
updated_at/by; UNIQUE(verein, kind) bzw. (tournament, kind). Standardtexte und Platzhalter in `registrations/mail_texts.py`.

### 3.5 Ergebnisse (`results`) ✅ umgesetzt

**Result**

| Feld | Typ | Hinweis |
|---|---|---|
| registration | OneToOne Registration | |
| value_1 | Int null | Punkte als Zahl, Zeit in **Sekunden** |
| value_2 | Int null | nur wenn `value2_enabled` |
| status | Choice: `OK`, `NICHT_ANGETRETEN`, `DISQUALIFIZIERT` | |
| entered_by | FK User | |
| updated_at | DateTime | |

Kein Eintrag = noch offen. Bei „nicht angetreten“ und „disqualifiziert“ werden keine Werte gespeichert (Constraint: `OK` braucht Wert 1).

Der Platz wird **nicht gespeichert**, sondern beim Anzeigen und Exportieren berechnet (siehe 4.4).

## 4. Regeln im Modell

### 4.1 Klassenermittlung (`determine_class(discipline, birth_year, gender, sport_year, promotion_target)` ✅)
1. `age = tournament.sport_year − archer.birth_year` → `AgeClass` mit `min_age ≤ age ≤ max_age`
2. Höhermeldung anwenden (4.2) → Ziel-Altersklasse
3. `CompetitionClass` suchen mit (discipline, Altersklasse, gender = archer.gender, sonst gemeinsame Wertung)
4. Keine Klasse gefunden → Fehlermeldung „In dieser Disziplin gibt es für diese Altersklasse keine Wettkampfklasse“

### 4.2 Höhermeldung
- Zulässig nur, wenn die eigene Altersklasse `promotable` ist **und** das Ziel stärker ist. Junioren → nur `HERREN_DAMEN`.
  Master → nur `HERREN_DAMEN`. Senioren → `MASTER` oder `HERREN_DAMEN`.
- Gilt immer im **selben Geschlecht** und für alle Disziplinen und Wettkämpfe.
- ✅ **Wegfall** (umgesetzt bei der Anmeldung): Ist das Ziel nicht mehr stärker als die eigene Altersklasse, wird die Höhermeldung bei der nächsten
  Klassenermittlung **automatisch gelöscht**. Beispiel: Ein Junior wird 21 und ist damit ohnehin Herr.
  Ein Master mit Höhermeldung Herren, der Senior wird, behält sie (laut WSV „bis auf Widerruf“).
- Der Melder kann die Höhermeldung am Schützen setzen und entfernen. In der Teilnehmerliste ist sie markiert.

### 4.3 Anmeldung
- Möglich nur bei Status `VEROEFFENTLICHT` und vor dem Meldeschluss. Der Sportleiter des Ausrichters darf auch danach nachmelden (✅ `POST /api/tournaments/{id}/registrations`).
  Beide Wege nutzen `registrations/services.py` (`create_start`).
- Bekannte Mitgliedsnummer (anderer Melder hat den Schützen schon angelegt):
  Der neue Melder muss Name und Jahrgang eingeben. **Gespeicherte Daten werden nie angezeigt** (Datenschutz).
  - Stimmen die Angaben überein: Der Schütze wird in „Meine Schützen“ übernommen.
  - Stimmen sie nicht überein: Die Anmeldung läuft trotzdem durch, mit den Daten des Melders als Snapshot. Der Sportleiter
    bekommt einen Hinweis „Mitgliedsnummer passt nicht zu Name/Jahrgang“. Die Stammdaten werden nicht überschrieben.
- Gleicher Name + Jahrgang, aber andere Mitgliedsnummer im selben Turnier: Die Anmeldung läuft durch, keine automatische Ablehnung.
  Der Sportleiter sieht in der Teilnehmerliste den Hinweis „möglicherweise doppelt gemeldet“.
- 💡 Beide Hinweise werden beim Anzeigen der Teilnehmerliste berechnet (Snapshot gegen Stammdaten bzw. Name + Jahrgang), nicht gespeichert.
- Zweite aktive Anmeldung in einer anderen Disziplin nur bei `allow_multiple_starts`.
- Stornieren durch den Melder ist bis zum Meldeschluss möglich, danach nur durch den Sportleiter (✅ `POST …/registrations/{rid}/cancel`, Mail an den Melder).

### 4.3a Eingangsvoraussetzungen ✅ (`registrations/workflow.py`)
- Offene Punkte je Anmeldung: `DOKUMENT_FEHLT`, `DOKUMENT_OFFEN`, `DOKUMENT_ABGELEHNT`, `ZAHLUNG_OFFEN`. Sind alle erfüllt
  (Dokument akzeptiert, Zahlung bestätigt), wird `confirmed_at` gesetzt und die Mail „Finale Bestätigung“ verschickt.
- Austausch des Dokuments bis zum Meldeschluss; ein neues Dokument macht eine bestätigte Anmeldung wieder vorläufig.
- Zum Meldeschluss (`process_deadline`, idempotent): Ablehnung bei fehlendem oder abgelehntem Dokument oder unbestätigter Gebühr.
  Ein **ungeprüftes Dokument gilt als gültig**. Nach dem Meldeschluss kann der Sportleiter kein Dokument mehr ablehnen, nur akzeptieren.
- Erinnerungsmail an die Sportleiter 3 Tage vor dem Meldeschluss (`REMINDER_DAYS_BEFORE`), wenn noch etwas zu prüfen ist.
- Nur bei Status `VEROEFFENTLICHT`. Wird der Meldeschluss in die Zukunft verschoben, werden `deadline_processed_at` und `reminder_sent_at` geleert.
- Auslösung: täglich `python manage.py process_registrations` (Cron) und zusätzlich beim Abruf der Teilnehmerliste bzw. „Meine Anmeldungen“.

### 4.4a Weitermeldung (Vereinsmeisterschaft)
- Ein Start gilt als **weitergemeldet**, wenn `forwarding_requested` gesetzt ist, das Ergebnis den Status `OK` hat und das Turnier
  im Status `ERGEBNISSE_FREIGEGEBEN` ist. Das wird berechnet, nicht gespeichert.
- Export „Weitermeldeliste“ (`GET /api/tournaments/{id}/export/forwarding`) für den Sportleiter des Ausrichters.
- Bei `kind = LIGA` gibt es keine Ergebniserfassung und keine Ergebnisliste. Die Teilnehmerliste ist die Liste der Interessenten.

### 4.4 Rangliste ✅ (`results/ranking.py`)
- Je `CompetitionClass`, nur Status `OK` mit Wert 1
- ✅ Zusammengelegte Klassen (`ShootingSetup.merged_into`) zählen in der Rangliste der **Zielklasse**
- ✅ Starts mit `custom_class`: eigene Rangliste je **(eigene Klasse, WSV-Basisklasse)**
- Sortierung Wert 1 (`POINTS` absteigend, `TIME` aufsteigend), dann Wert 2 (gleiche Logik), sonst gleicher Platz
  (z. B. 1, 2, 2, 4)
- `NICHT_ANGETRETEN` und `DISQUALIFIZIERT` stehen ohne Platz am Ende der Klasse

## 5. Berechtigungen

| Aktion | Wer |
|---|---|
| Stammdaten pflegen | Admin (`is_staff`) |
| Verein anlegen/löschen, Name/Kennung/Region ändern | Admin |
| Verein per Selbstregistrierung anlegen (wird dabei Sportleiter) | jeder, wenn `ALLOW_REGISTRATION=True` |
| Vereinsdaten (Website, E-Mail, Beschreibung, Logo) pflegen, Sportleiter einladen/entfernen | Sportleiter des Vereins |
| Turnier anlegen/bearbeiten | Sportleiter des Vereins (`Verein.mitarbeiter`) |
| Teilnehmerliste, Export, Nachmeldung | Sportleiter des ausrichtenden Vereins |
| Ergebnisse erfassen und freigeben | Sportleiter des ausrichtenden Vereins |
| Eigene Schützen und Anmeldungen | Melder (Token mit `scope=registrant`) |
| Turnierliste, freigegebene Ergebnisse | öffentlich |

Die Prüfung läuft im API-Code über eine Hilfsfunktion `sportleiter_verein_ids(user)` / `is_sportleiter(user)` (`vereinsverwaltung/utils.py`). Die Gruppe „Sportleiter“
mit globalen Permissions bleibt zusätzlich, damit `PermGuard` im Frontend Menüs ein- und ausblenden kann.

## 6. Technische Voraussetzungen
- `MEDIA_ROOT`/`MEDIA_URL` in `settings.py` ergänzen, im Docker ein Volume für `/app/media`
- PDF-Auslieferung nur über einen API-Endpoint mit Rechteprüfung bzw. öffentlich bei veröffentlichten Turnieren, nicht direkt über `/media/`
- PDF-Anzeige neben dem Formular (01, 3.2/3.3): Endpoint liefert mit `Content-Disposition: inline`. Für die Einbettung per `<iframe>`
  braucht diese Antwort `X-Frame-Options: SAMEORIGIN` (Django-Standard ist `DENY`, z. B. per `@xframe_options_sameorigin`).
  Im Entwurf zeigt das Frontend die gerade hochgeladene Datei lokal an (`URL.createObjectURL`), noch vor dem Speichern.
- PostgreSQL für Produktion. Die bedingte Eindeutigkeit (`UniqueConstraint(condition=…)`) funktioniert in SQLite und PostgreSQL.

## 7. Offene Punkte
- ❓ Datenschutz: Löschfrist für Melder ohne Anmeldungen und für alte Snapshots (Vorschlag: Melder nach 24 Monaten Inaktivität löschen)
- ✅ Der Melder darf die Angaben zu seinen Schützen ändern (umgesetzt): immer den eigenen Eintrag (`ArcherContact`), die Stammdaten nur, solange
  kein anderer Melder den Schützen in seiner Liste hat. Bestehende Anmeldungen bleiben dank Snapshot unverändert.
- ❓ Die **Höhermeldung** liegt am gemeinsamen Schützen (`Archer`), nicht am Eintrag des Melders. Ein zweiter Melder mit derselben Mitgliedsnummer
  sieht sie deshalb und kann sie ändern. Das passt zur Regel „gilt für den Schützen“ (01b, R5), weicht aber von „nie fremde Angaben zeigen“
  ab. Soll das so bleiben?
