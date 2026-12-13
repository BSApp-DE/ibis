# AGENTS.md

This file provides guidance to OpenCode when working with code in this repository.

## Stack

- **Backend:** Django 6 + Django Ninja (REST/OpenAPI) + django-ninja-jwt
- **Frontend:** SvelteKit 2 + Svelte 5 (runes mode) + TypeScript + Bootstrap 5 / Sveltestrap
- **Database:** SQLite (dev); swap to PostgreSQL/MySQL for production
- **Auth:** JWT access tokens (15 min) + refresh tokens (7 days, rotating)

## Commands

### Backend
```bash
cd backend
source .venv/bin/activate
python manage.py migrate
python manage.py runserver          # http://localhost:8000
python manage.py check              # Django system checks
python manage.py test accounts      # Run accounts app tests
python manage.py test accounts.tests.MyTestCase  # Run a single test class
```

### Frontend
```bash
cd frontend
npm run dev        # http://localhost:5173
npm run build
npm run check      # TypeScript + Svelte type checking
npm run lint       # Prettier + ESLint (check only)
npm run format     # Auto-format
```

API docs (Swagger UI): `http://localhost:8000/api/docs`

## Architecture

### Backend layout
- `backend/backend/` — project config: `settings.py`, `urls.py` (routes `/api/`, `/django-admin/` and an SPA catch-all serving `index.html`)
- `backend/api.py` — central `NinjaExtraAPI` instance; registers JWT controller and all app controllers here
- `backend/accounts/` — auth module: `api.py` (AuthController with `/auth/register`, `/auth/me`, `/auth/profile`, `/auth/change-password`), `schemas.py` (Pydantic: RegisterSchema, UserSchema)
- `backend/user_management/` — user/group management: `api.py` (UserController at `/users`, GroupController at `/groups`), `schemas.py`
- `backend/vereinsverwaltung/` — Vereine (aus Bennu übernommen): Modelle `Region` (Hierarchie), `Verein` (M2M `mitarbeiter` = Sportleiter), `VereinsEinladung`; `api.py` (RegionController `/regionen`, PublicRegionController `/public/regionen`, VereinController `/vereine`), `utils.py` (`is_sportleiter`, `sportleiter_verein_ids`), `images.py` (Pillow-Prüfung für Logo-Uploads)
- `backend/accounts/captcha.py` — Proof-of-Work-Captcha (HMAC, stateless) für die Registrierung; `backend/backend/request_utils.py` (Client-IP, Rate-Limit über Cache); `backend/backend/mail_utils.py` (`send_branded_mail`, Templates in `backend/templates/emails/`)
- `python manage.py seed_roles` legt die Gruppen „Sportleiter“ und „Admin“ an (läuft im `entrypoint.sh`)
- `backend/masterdata/` — Stammdaten: `Discipline`, `AgeClass` (Altersgrenzen, **nicht** jahresabhängig; Jahrgänge per `birth_years(sport_year)`), `CompetitionClass` (Nr., Geschlecht leer = gemeinsame Wertung; keine Gültigkeit, alle Klassen gelten immer); `sport_year_for(date)` (Sportjahr beginnt am 1.10., `SPORT_YEAR_START_MONTH`); `find_competition_class(...)`; `ClassSetup` = Entfernung/Auflage bzw. Pflock je Klasse und Wettkampf (Data-Migration `0007`), `shooting_setup()` löst „bXXX“ auf, `face_rank`/`PEG_ORDER` für die Sortierung der Teilnehmerliste; Data-Migration `0002_seed_wsv_classes` mit den WSV-Klassen; API `/api/masterdata/*` öffentlich, nur lesen (`/masterdata/classes?sport_year=&competition_type=` liefert Jahrgänge und `setup_label`; `/masterdata/class-table?sport_year=` = Klassentabelle wie das PDF „WSV-Jahrgangsstufen“, `ClassSetup.championship/arrows/team/face_option` + `CompetitionRule` (Regelwerksverweis) aus Data-Migration `0009`)
- `backend/tournaments/` — Modell `Tournament` (`sport_year` = Referenz für die Klassen; vorbelegt aus `date_from`, editierbar ±1 Jahr, leer = neu berechnen) (Turnierart `kind`, Wettkampf, Termin, Meldeschluss als Datum (ganzer Tag, `deadline_passed()`), Ort, Ausschreibungs-PDF unter `MEDIA_ROOT/announcements/` mit Zufallsnamen, `extraction` = Vorbelegung + Fundstellen, Weitermeldung, Ergebniswerte, Status); `api.py` (TournamentController `/tournaments`); `extraction.py` = regelbasierte PDF-Vorbelegung (Titel, Turnierart, Wettkampf, Termin, Meldeschluss, Ort) mit `pdfplumber`, Schlüsselbegriffe als Konstanten oben im Modul. Regressionstest gegen `docs/Beispiele/` (`EXPECTED` in `tests.py`; neue Beispiel-PDFs dort mit erwarteten Werten eintragen)
- `backend/registrations/` — Anmeldung: `Registrant` (Melder, nur E-Mail, kein User), `MagicLinkToken` (SHA-256-Hash, 30 min, einmalig), `Archer` (UNIQUE Verband + normalisierte Mitgliedsnummer), `ArcherContact` („Meine Schützen“ mit den **eigenen** Angaben des Melders – Datenschutz: nie fremde Angaben zeigen), `Registration` (ein Start, Snapshot, Weitermeldung, Einwilligung, Status AKTIV/STORNIERT/ABGELEHNT, Anmeldenummer `A-0042` je Turnier, `confirmed_at` leer = vorläufig, Schießzettel + Prüfstatus, Gebühr-Snapshot, Zahlungsbestätigung); `services.py` = gemeinsame Logik für Selbstanmeldung und Nachmeldung (`create_start`, `clean_archer_input`) sowie Sortierung von Liste und Export (`participant_entries`); `Registration.document_required`/`payment_required` statt der Turnier-Flags prüfen (Nachmeldungen haben keine Voraussetzungen); `workflow.py` = Eingangsvoraussetzungen (offene Punkte, finale Bestätigung, Ablehnung zum Meldeschluss `process_deadline` idempotent, Erinnerung an Sportleiter 3 Tage vorher, alle Mails); `mail_texts.py` = anpassbare Melder-Mails (Standardtexte `KINDS`, Platzhalter, Turnier → Verein → Standard, Freitext maskiert → HTML), `MailText` (Verein oder Turnier), `workflow.build_mail()`; Gebühr 0 € → `Registration.payment_required` False (keine Überweisung); `documents.py` = Schießzettel prüfen (Bilder → JPEG ohne EXIF, PDF-Signatur, 10 MB); `manage.py process_registrations` täglich per Cron (läuft zusätzlich beim Abruf der Listen); Gebühren am Turnier: `TournamentAffiliation`, `TournamentFee` (Klassengruppe JUGEND/ERWACHSENE × Zugehörigkeit), Veröffentlichen nur mit vollständiger Tabelle; Klassen je Turnier: `Tournament.excluded_classes` (abgewählte WSV-Klassen, leer = alle), `TournamentClass` (eigene Wahlklasse mit Basisklassen, Entfernung/Auflage, Weitermeldung ja/nein), `ClassTemplate` (Vorlage je Verein, beim Speichern per Name aktualisiert), `Tournament.class_options(cc)` = wählbare Klassen, leer = keine Anmeldung; `Registration.custom_class` + `tournaments.models.setup_for()` für Entfernung/Auflage; `auth.py` = Melder-JWT (PyJWT, eigener Schlüssel aus SECRET_KEY, `scope=registrant`, `RegistrantAuth`; wird von `JWTAuth` nicht akzeptiert und umgekehrt); Klassen über `masterdata.determine_class` (inkl. Höhermeldung/Wegfall). `masterdata.Federation` = Landesverbände mit Mitgliedsnummer-Muster
- `backend/results/` — Ergebnisse: `Result` (OneToOne Registration, Punkte oder Sekunden), `ranking.py` (`ranked_entries`, `ranking_groups`: bXXX bei der Zielklasse, eigene Klassen je Basisklasse, Platz wird berechnet), `exports.py` (Ergebnis- und Weitermeldeliste), `api.py` (Erfassen nur bei `VEROEFFENTLICHT`; Freigabe erst nach Meldeschluss und vollständig, danach gesperrt; keine Ergebnisse bei `LIGA`)
- Tests: `backend/tests_base.py` (`BaseAPITestCase` mit Helfern), `python manage.py test accounts vereinsverwaltung masterdata tournaments registrations results`

**New Django app convention:** When adding a new top-level `/api/` resource, create a new Django app (`__init__.py`, `schemas.py`, `api.py`), register its controller in `backend/api.py`. `apps.py` is optional — only needed for signals or custom `ready()` hooks.

### Frontend layout
- `src/lib/api/client.ts` — low-level `HTTPClient`; throws `APIError` on non-2xx
- `src/lib/api/auth.ts` — typed wrappers: `login`, `register`, `me`, `refresh`
- `src/lib/stores/auth.svelte.ts` — `AuthStore` (Svelte 5 runes); persists tokens to `localStorage`, exposes `login`, `register`, `logout`, `refresh`
- `src/lib/config.ts` — reads `PUBLIC_API_URL` and `PUBLIC_ALLOW_REGISTRATION` from env
- `src/routes/` — file-based routing; `+layout.svelte` initializes auth state and renders navbar

### Auth flow
Login/register → `authApi` → Django Ninja endpoint → JWT token pair → stored in `AuthStore` → attached as `Authorization: Bearer <token>` on subsequent requests via `HTTPClient`.

## Docker

The app runs as a single container: Django serves both the REST API and the SvelteKit SPA.

```bash
docker build -t webapp .
docker run -p 8000:8000 \
  -e SECRET_KEY=changeme \
  -e ALLOWED_HOSTS=localhost \
  -e ALLOW_REGISTRATION=False \
  webapp

# Or with docker-compose:
docker compose up --build
```

**Build flow:** Node (stage 1) builds the SvelteKit static files → Python image (stage 2) runs Django. The frontend `build/` directory is copied to `/app/frontend_build/` and served by whitenoise from the root URL. Django's catch-all view (`urls.py`) serves `index.html` for SPA routes. Django admin static files are served at `/static/` (collected on startup).

**`ALLOW_REGISTRATION`** (default `False`) is read by Django at runtime and exposed via `GET /api/config` so the frontend can show/hide the Register link without a rebuild.

## Environment

Copy `backend/.env.dev` to `backend/.env` (gitignored). `settings.py` reads it via `load_dotenv()`, which only looks for a file named `.env`
(searched from `backend/backend/` upwards). Without it Django falls back to `DEBUG=False` and an empty `ALLOWED_HOSTS` and refuses to start
(`CommandError: You must set settings.ALLOWED_HOSTS if DEBUG is False`). Key variables:
- `SECRET_KEY` — Django secret key
- `DEBUG` — `True` in dev, `False` in prod
- `ALLOWED_HOSTS` — comma-separated, dev: `localhost,127.0.0.1`
- `ALLOW_REGISTRATION` — set to `False` to disable public sign-up
- `CORS_ALLOWED_ORIGINS` — add frontend origin in production

Frontend: `frontend/.env.example` (`PUBLIC_API_URL`, `PUBLIC_ALLOW_REGISTRATION`) is optional in dev. 

In Docker the frontend API URL is hardcoded to `/api` (same origin); the Vite dev server proxies `/api` → `http://localhost:8000` locally so no env var is needed in dev either.

## MFA (Multi-Faktor-Authentifizierung)

MFA ist für alle Benutzer verpflichtend. Der Login-Ablauf ist zweistufig:

1. `POST /api/auth/login` – Credentials prüfen → 6-stelligen PIN per E-Mail senden (oder TOTP wenn konfiguriert) → gibt `{mfa_token, method}` zurück
2. `POST /api/auth/mfa/verify` – PIN/TOTP prüfen → gibt JWT-Tokens zurück
   `POST /api/auth/mfa/resend` – neuer Code zur laufenden Anmeldung (höchstens 3-mal, Fehlversuche zählen weiter)

`accounts/login.py` prüft das Passwort für API und Django-Admin: 10 Fehlversuche je IP → 15 Minuten Sperre, Benutzername ohne Groß-/Kleinschreibung

**Methoden:**
- **E-Mail (Standard):** 6-stelliger Code, 5 min gültig, wird per E-Mail gesendet
- **TOTP:** Authenticator-App (z.B. Google Authenticator). Einrichten über `/profile` (QR-Code-Scan)

**DEV:** E-Mails werden in der Konsole ausgegeben (`EMAIL_BACKEND = backend.mail_console.ReadableConsoleBackend` wenn `DEBUG=True`): Klartext statt roher MIME-Nachricht, Links am Ende einzeln aufgelistet. Djangos Standard-Konsolen-Backend gibt quoted-printable aus (`=` → `=3D`, Umbrüche mit `=`), daraus kopierte Links sind kaputt

**Django Admin** (`/django-admin/`): Login ebenfalls zweistufig – Credentials → MFA-PIN-Formular im Admin-Stil → Session

**Backend-Modelle (`accounts`):**
- `MFAConfig` – TOTP-Secret pro User (OneToOne)
- `MFAChallenge` – temporäre PIN/TOTP-Challenge (Token ↔ User, method, expires_at)

**TOTP-Endpoints:**
- `POST /api/auth/totp/setup` – Secret generieren, QR-URI zurückgeben
- `POST /api/auth/totp/confirm` – TOTP aktivieren (PIN bestätigen)
- `DELETE /api/auth/totp` – TOTP deaktivieren (fällt auf E-Mail zurück)

**Frontend:**
- `auth.login(username, password)` → setzt `auth.mfaPending = true` + `auth.mfaMethod`
- `auth.verifyMfa(pin)` → schließt Login ab, speichert Tokens
- TOTP-Setup in `/profile` integriert (QR-Code via `qrcode` npm-Paket)

**Env-Variablen (Produktion):**
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
- `DEFAULT_FROM_EMAIL` (default: `noreply@webapp.local`)
- `FRONTEND_URL` (Adresse für Links in E-Mails), `DB_PATH` (SQLite-Datei, in Docker `/app/data/db.sqlite3`)
- `MFA_APP_NAME` (Name in der Authenticator-App, default: `Ibis`)

## RBAC / Berechtigungen

Django's eingebautes Groups-&-Permissions-System wird genutzt. Gruppen und Rechte werden über `/api/auth/me` ans Frontend geliefert.

### Backend
- Gruppen und Rechte im Django Admin verwalten (`/django-admin/`)
- Permissions haben das Format `app_label.codename` (z.B. `accounts.view_report`)
- `user.get_all_permissions()` gibt alle Rechte inkl. Gruppenrechte zurück
- API-Endpoints per Decorator absichern:
  ```python
  from ninja_jwt.authentication import JWTAuth
  from ninja_extra import route
  # Nur eingeloggte User:
  @route.get('/data', auth=JWTAuth())
  # Nur Staff:
  def my_view(self, request):
      if not request.user.is_staff:
          raise HttpError(403, 'Forbidden')
  ```

### Backend-Endpoints

**accounts:**
- `PATCH /api/auth/profile` — E-Mail ändern (JWTAuth)
- `POST /api/auth/change-password` — Passwort ändern (JWTAuth, benötigt `current_password`)

**user_management:**
- `GET /api/users` — alle User auflisten (`auth.view_user` oder is_staff)
- `POST /api/users` — User anlegen (`auth.add_user` oder is_staff)
- `PATCH /api/users/{id}` — User bearbeiten: `is_staff`, `is_active`, `groups` (IDs) (`auth.change_user` oder is_staff)
- `DELETE /api/users/{id}` — User löschen, eigener Account nicht löschbar (`auth.delete_user` oder is_staff)
- `GET /api/groups` — alle Rollen auflisten inkl. Berechtigungen (`auth.view_group` oder is_staff)
- `POST /api/groups` — Rolle anlegen mit Berechtigungen (`auth.add_group` oder is_staff)
- `PATCH /api/groups/{id}` — Rolle bearbeiten: Name + Berechtigungen (`auth.change_group` oder is_staff)
- `DELETE /api/groups/{id}` — Rolle löschen (`auth.delete_group` oder is_staff)
- `GET /api/permissions` — alle vergabbaren Berechtigungen auflisten (`auth.add_group` oder `auth.change_group` oder is_staff); interne Apps (admin, contenttypes, sessions) werden gefiltert

**tournaments:**
- `GET|POST /api/tournaments`, `GET|PATCH|DELETE /api/tournaments/{id}`, `POST /api/tournaments/extract` (PDF auswerten, speichert nichts), `PATCH|GET|DELETE /api/tournaments/{id}/announcement` (PDF hochladen/inline ausliefern/löschen; nur echte PDFs bis 10 MB). Sportleiter nur Turniere eigener Vereine; Rechte `tournaments.*_tournament` (in `seed_roles`). `/media/` liefert nur Vereinslogos (`verein_logos/`), PDFs und Schießzettel nur über die API
- Mailtexte: `GET /api/vereine/{id}/mail-texts`, `PUT|DELETE /api/vereine/{id}/mail-texts/{kind}`, `POST …/{kind}/preview`; dasselbe unter `/api/tournaments/{id}/mail-texts` (`registrations/mail_texts_api.py`)
- `GET /api/tournaments/class-templates?verein_id=`, `DELETE /api/tournaments/class-templates/{id}` — Vorlagen eigener Klassen je Verein; Turnier-Payload mit `excluded_class_ids` und `custom_classes`
- `GET /api/tournaments/{id}/registrations` — Teilnehmerliste für den Sportleiter (Hinweise `data_mismatch`, `possible_duplicate`)
- `GET /api/tournaments/{id}/export/participants` — Teilnehmerliste als `.xlsx` (`registrations/exports.py`, aktive Starts, gleiche Reihenfolge wie die Liste; Texte nie als Formel)
- `POST /api/tournaments/{id}/registrations` — Nachmeldung durch den Sportleiter (auch nach Meldeschluss, `entered_by`, sofort bestätigt ohne Voraussetzungen, E-Mail optional), `POST …/registrations/class-preview` (speichert nichts), `POST …/registrations/{rid}/cancel` (Storno, Mail `STORNIERT`)
- `GET|PUT /api/tournaments/{id}/results` (PUT speichert nur die übergebenen Zeilen, `status` leer = entfernen), `POST …/results/release`, `POST …/results/withdraw`, `GET …/export/results`, `GET …/export/forwarding`; öffentlich: `GET /api/public/results`, `GET /api/public/results/{id}` (reduzierte Felder, nur freigegebene)
- `DELETE /api/tournaments/{id}` nur ohne Anmeldungen (sonst absagen)

**registrations (Melder, Token aus `/registrant/verify`):**
- `GET /api/public/tournaments` (nur `is_public`; `?date_from=&date_to=` für den Kalender, max. 400 Tage), `GET /api/public/tournaments/{id}`, `GET /api/public/tournaments/{id}/announcement` — öffentlich, nur `VEROEFFENTLICHT`
- `POST /api/registrant/login` (Link per Mail, gleiche Antwort für jede Adresse, Rate-Limit), `POST /api/registrant/verify` (Token einlösen → Melder-JWT), `GET /api/registrant/me`
- `GET|POST /api/registrant/archers`, `PATCH|DELETE /api/registrant/archers/{id}` („Meine Schützen“, `id` = ArcherContact)
- `GET /api/registrant/tournaments/{id}/class-preview?archer_id=`, `POST /api/registrant/tournaments/{id}/registrations`, `GET /api/registrant/registrations`, `POST /api/registrant/registrations/{id}/cancel` (bis Meldeschluss), `POST|GET /api/registrant/registrations/{id}/document` (Schießzettel hochladen, multipart `file`, bis Meldeschluss / ansehen)
- Sportleiter: `GET /api/tournaments/{tid}/registrations/{rid}/document`, `POST …/document/accept`, `POST …/document/reject` (`reason`, nur bis Meldeschluss), `POST …/payment/confirm`, `POST …/payment/revoke`
- `GET /api/masterdata/federations`

**vereinsverwaltung:**
- `GET /api/regionen`, `GET /api/public/regionen` (öffentlich), `GET|POST /api/vereine`, `GET|PATCH|DELETE /api/vereine/{id}`, `PATCH|DELETE /api/vereine/{id}/logo`, `GET /api/vereine/{id}/benutzer`, `POST|DELETE /api/vereine/{id}/benutzer/{uid}`, `POST /api/vereine/{id}/einladen`, `GET /api/vereine/{id}/einladungen`, `DELETE /api/vereine/{id}/einladungen/{eid}`. Sportleiter sehen nur eigene Vereine; Anlegen/Löschen sowie Name/Kennung/Region nur Staff

**accounts (Registrierung):**
- `POST /api/auth/password-reset/request` (`identifier` = Benutzername oder E-Mail; immer gleiche Antwort, Rate-Limit), `POST /api/auth/password-reset/confirm` (`uid`, `token`; 410 = Link ungültig) — `accounts/password_reset.py`, Django-Token, 1 Stunde (`PASSWORD_RESET_TIMEOUT`), beendet alle Sitzungen, umgeht MFA nicht; Seiten `/passwort-vergessen`, `/passwort-neu`
- `GET /api/auth/captcha`, `POST /api/auth/register` (legt User + Verein an, macht ihn zum Sportleiter), `GET /api/auth/einladung/{token}`, `POST /api/auth/einladung/{token}/registrieren`

### Frontend-Seiten
- `/profile` — E-Mail + Passwort ändern, Gruppen anzeigen
- `/verwaltung` — Kachel-Übersicht (Bennu-Stil) für Vereine und Benutzer
- `/verwaltung/benutzer` — Benutzerverwaltung (Tabelle + Edit-Modal), Gruppenübersicht; nur mit Admin-Recht
- `/klassen` — Klassentabelle (öffentlich, im Menü; ersetzt das PDF „WSV-Jahrgangsstufen“): Sportjahr (`?jahr=`), Filter Disziplin/Wettkampf, Druck quer
- `/` — Startseite: Begrüßung + öffentliche Turniere als Liste oder Kalender (`TournamentCalendar.svelte`)
- `/verwaltung/turniere`, `/verwaltung/turniere/[id]` (`neu` = anlegen) — Turnierliste und Maske mit Reitern (`?bereich=`): Übersicht (nur bestehende; Checkliste, Statusaktionen, Anmeldelink, Kurzfassung), Grunddaten (Ausschreibung links, Vorbelegung mit Fundstellen), Klassen & Wertung, Anmeldung. Zustand aller Reiter in `lib/tournamentForm.svelte.ts` (`TournamentForm`: `payload()`, `dirty`, `issues` je Reiter; neue Felder dort in `load`, `payload` und ggf. `issues` ergänzen), Komponenten in `lib/components/tournament/`. Das Formular ist `novalidate`, Pflichtfelder prüft `issues`; Knöpfe in den Reitern brauchen `type="button"`, sonst speichern sie
- `/verwaltung/turniere/[id]/mailtexte` — Mailtexte des Turniers (`MailTextsEditor.svelte`, auch auf der Vereinsseite)
- `/verwaltung/turniere/[id]/teilnehmer` — Teilnehmerliste (Sportleiter) mit Spalte „Voraussetzungen“ (Schießzettel prüfen im `DocumentModal`, Zahlung bestätigen), Filter „Nur zu prüfen“ (`?pruefen=1`)
- `/verwaltung/turniere/[id]/ergebnisse` — Ergebniserfassung (Tabelle, Eingabetaste = nächste Zeile), Rangliste (`?ansicht=rangliste`), Freigabe, Exporte; `/ergebnisse`, `/turniere/[id]/ergebnisse` — öffentliche Ergebnislisten (`ResultRanking.svelte`); Zeitformat in `lib/resultValue.ts`
- `/hilfe` (öffentlich), `/hilfe/verwaltung` (nur angemeldet) — Hilfeseiten (`HelpPage.svelte`); Texte in `lib/help/{de,en}.ts` (statt i18n-JSON, da lange strukturierte Texte; `**fett**` = wörtliche Beschriftung der Oberfläche). Bei geänderten Abläufen oder Beschriftungen mitpflegen
- `/turniere` (öffentlich), `/turniere/[id]/anmelden` (PDF links, Anmeldung rechts), `/melder/login` (Link anfordern; mit `?token=…&next=…` automatisch einlösen und zur Zielseite weiter, `next` nur `/turniere/{id}/anmelden` oder `/melder`), `/melder` (Meine Anmeldungen + Meine Schützen). Melder-Sitzung in `stores/registrant.svelte.ts` (getrennt von `auth`)
- `/verwaltung/vereine`, `/verwaltung/vereine/[id]` (`neu` = anlegen, nur Admin) — Vereinsliste und -pflege inkl. Logo, Sportleiter, Einladungen
- `/register` — Registrierung mit Vereinsanlage + Captcha (nur wenn `ALLOW_REGISTRATION`); `/einladung/[token]` — Konto über Einladung anlegen

### Frontend-Store
- `auth.hasPermission('app.codename')` — prüft ein einzelnes Recht
- `auth.hasGroup('Gruppenname')` — prüft Gruppenmitgliedschaft
- `auth.user.is_staff` — prüft Django-Staff-Flag

**Template-Level Guard** (`src/lib/components/PermGuard.svelte`):
```svelte
<!-- Inhalt nur bei Berechtigung anzeigen -->
<PermGuard permission="accounts.view_report">
  <ReportTable />
</PermGuard>

<!-- Mit Fallback -->
<PermGuard group="Redakteure" fallback={noAccessSnippet}>
  <EditButton />
</PermGuard>
```

**Routen-Guard** (in `+page.svelte` oder `+layout.svelte`):
```svelte
import { goto } from '$app/navigation';
import { auth } from '$lib/stores/auth.svelte';

$effect(() => {
  if (auth.initialized && !auth.hasPermission('myapp.view_dashboard')) {
    goto('/');
  }
});
```

## Projektdokumentation (Bogenturnier)

Die fachliche Planung liegt in `docs/projekt/` (Übersicht in `README.md`): `01-fachliche-anforderungen.md`, `01a-wettkampfklassen-2027.md` (Klassentabelle), `01b-hoehermeldung.md` (Höhermeldung/Klassenermittlung), `02-technische-anforderungen.md`, `02a-datenmodell.md` (Datenmodell V1), `03-stand-der-arbeiten.md` (Entscheidungslog, Stand, nächste Schritte), `04-sonstiges.md` (Projektrahmen, Glossar, Ideen). Quell-PDFs (DSB-SpO, WSV-Tabelle, Beispiel-Ausschreibungen) liegen in `docs/`. Zu Beginn einer Sitzung `03-stand-der-arbeiten.md` lesen. Ergebnisse von Besprechungen und Entscheidungen dort laufend nachtragen.

## Internationalisierung (i18n)

- Bibliothek: **svelte-i18n** (Runtime-basiert, Svelte Store `$_`)
- Sprachen: **DE** und **EN** (leicht erweiterbar)
- Übersetzungsdateien: `frontend/src/lib/i18n/en.json` und `de.json`
- Setup-Modul: `frontend/src/lib/i18n/index.ts` — `setupI18n()` wird in `+layout.ts` (nicht `.svelte`) aufgerufen, danach `await waitLocale()` um Hydration-Fehler zu vermeiden
- Sprachpersistenz: `localStorage` (`locale`-Key), wird in `setupI18n()` wiederhergestellt
- Kein URL-Routing (`/de/`, `/en/`) — Sprachumschalter (DE | EN) sitzt in der Navbar
- Fehlermeldungen: Translation Keys statt fester Strings; API-Detail-Meldungen vom Backend werden direkt angezeigt (kein Frontend-i18n)
- Neue Übersetzungen immer in **beide** JSON-Dateien eintragen

## Frontend component conventions

- **Sveltestrap first**: Use Sveltestrap components (`Navbar`, `Button`, `Card`, `Alert`, `Form`, `Spinner`, …) — never plain HTML if a Sveltestrap equivalent exists
- **Bootstrap utilities**: Use Bootstrap utility classes (`d-flex`, `w-100`, `text-muted`, `mt-3`, …) for layout and spacing
- **Custom CSS only as last resort**: `<style>` blocks only for things Bootstrap cannot express (e.g. `min-height: calc(100vh - 56px)`)
- **Bootstrap Icons**: Use Sveltestrap `<Icon name="…" />` (requires `bootstrap-icons` package, already installed)
- **Reusable components** live in `src/lib/components/`:
  - `FormField.svelte` — `FormGroup` + `Label` + icon-prefixed `input.form-control`; props: `id`, `label`, `type`, `value` (bindable), `placeholder`, `required`, `autocomplete`, `icon`
  - `AuthCard.svelte` — centered Card layout for login/register; prop: `title`, snippet: `children`
  - `PermGuard.svelte` — renders children only if permission/group check passes; props: `permission`, `group`, snippet: `fallback`
  - `PdfViewer.svelte` — PDF per Blob-/Object-URL im iframe neben einem Formular; props: `url`, `title`
  - `RegistrationLink.svelte` — Anmeldelink als Text (Kopieren) und QR-Code (Vorschau, Download PNG/SVG); props: `url`, `title`
  - `ArcherForm.svelte` — Schütze anlegen/bearbeiten (Verband, Mitgliedsnummer mit Musterprüfung, Höhermeldung); props: `federations`, `archer`, `saving`, `onsave`, `oncancel`
  - `lib/format.ts` — `fmtDate`, `fmtDateTime`, `fmtRange`; `lib/requirements.ts` — `registrationState` (Badge bestätigt/vorläufig/abgelehnt/storniert), `fmtEuro`
  - `TournamentClasses.svelte` — Klassenauswahl in der Turniermaske (WSV-Klassen abwählen, eigene Klassen im Modal, Vorlagen); props: `classes`, `excluded`/`customs` (bindable), `templates`, `usesPeg`, `forwardingEnabled`, `onDeleteTemplate`
  - `TournamentCalendar.svelte` — Monatskalender der öffentlichen Turniere, lädt je Monat selbst
  - `LateRegistrationModal.svelte` — Nachmeldung durch den Sportleiter (PDF links, Schütze → Disziplin/Klasse); props: `open`, `tournamentId`, `onClose`, `onEntered`
  - `DocumentModal.svelte` — Schießzettel (Bild oder PDF, Blob-URL) im Modal; props: `open`, `url`, `contentType`, `title`, `onClose`, Snippets `children`, `footer`
  - Aus Bennu übernommen: `DataTable.svelte` (Filter, Sortierung, Paging), `ConfirmModal.svelte` (Pflicht vor jedem Löschen gespeicherter Daten; bei endgültigem Löschen mit `acknowledge` = Häkchen, kein `window.confirm`), `PageHeader.svelte`, `Breadcrumb.svelte`, `FormFooter.svelte`, `ToastContainer.svelte` (+ `stores/toast.svelte.ts`, `toastFromError`)
- **Optik nach Bennu-Styleguide** (`docs/liga/`, nicht im Git): `src/app.css` mit Poppins/Bitter, Dark Mode über `data-bs-theme` (`stores/theme.svelte.ts`), Navbar mit Logo `lib/assets/ibis-logo.png`. Neue Seiten: `Container xl class="py-4"` + Breadcrumb + PageHeader

## Code conventions

- Frontend uses **Svelte 5 runes** (`$state`, `$derived`, `$effect`) — do not use legacy stores or `writable()`
- Svelte files are forced into runes mode globally via `svelte.config.js`
- Prettier: tabs, single quotes, 100-char line width (configured in `frontend/.prettierrc`)
- German locale and `Europe/Berlin` timezone are set in Django settings

## Security Rules (non-negotiable)

Diese Regeln gelten für JEDEN generierten Code ohne Ausnahme. Bei Unsicherheit
lieber nachfragen als eine unsichere Implementierung vorschlagen.

- **Kein Raw-SQL** — ausschließlich Django ORM oder parametrisierte Queries
- **Keine Secrets im Code** — SECRET_KEY, Passwörter, API-Keys gehören in `.env`, nie in den Code oder Kommentare
- **Jeder neue API-Endpoint** braucht explizit eine Auth-Klasse — `auth=JWTAuth()` für Benutzer, die eigene Melder-Auth (`scope=registrant`) für Melder-Endpunkte — niemals vergessen. Einzige Ausnahme: bewusst öffentliche Endpunkte (Turnierliste, freigegebene Ergebnisse) mit reduzierten Schemas (keine Mitgliedsnr., kein Jahrgang, keine E-Mail); im Code als öffentlich kommentieren
- **Berechtigungsprüfung** vor jedem Datenzugriff — `is_staff` oder Permission-Check
- **Pydantic-Schemas** für alle Benutzereingaben auf Django-Seite — keine ungefilterten Daten
- **CORS** nie auf `*` setzen — nur explizite Origins in `CORS_ALLOWED_ORIGINS`
- **MFA-Pflicht** darf nicht umgangen werden — kein Endpoint darf den MFA-Schritt überspringen
- **IDOR verhindern** — bei Objektzugriffen immer prüfen ob der anfragende User der Eigentümer ist
- **`DEBUG=True`** niemals in produktionsrelevantem Code vorschlagen
- **Passwörter** nur mit Django's `make_password` / `check_password` — niemals selbst hashen

Nach jeder Implementierung: Rufe den @security Subagenten auf um die Änderungen zu prüfen.

## Working with OpenCode

- Whenever a conversation surfaces information useful for this file, update `AGENTS.md` immediately without waiting to be asked.
- **Fachliche Informationen** (Domänenregeln, Berechnungslogik, Exportformate, Prozessbeschreibungen) gehören in **[fachlichkeit.md](fachlichkeit.md)** — dort automatisch ergänzen, sobald sie im Chat auftauchen.
- **Planung vor Umsetzung:** Vor jeder Implementierung zuerst kurz und knapp erklären, wie die Umsetzung geplant ist. Erst nach ausdrücklicher Genehmigung beginnen.
- **Security-Review nach jeder Umsetzung:** Nach dem Implementieren eines Features den @security Subagenten aufrufen oder `/security-check` ausführen — vor dem git commit.
