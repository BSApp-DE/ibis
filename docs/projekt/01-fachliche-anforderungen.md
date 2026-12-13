# Fachliche Anforderungen

> Stand: 2026-12-13

## 1. Ziel des Systems ✅

Plattform für **mehrere Vereine** zur Ausschreibung von Bogenturnieren, zur **Anmeldung** von Teilnehmern
mit **Wettkampfklasse** und zur **Erfassung der Ergebnisse** (ein Wert, optional ein zweiter Wert je Teilnehmer).

Bewusst **nicht** im Umfang ✅:
- Keine Einschränkung oder Modellierung der Turnierart (Runden, Passen, Distanzen, Auflagen)
- Keine pfeilgenaue Ergebniserfassung

## 2. Rollen

| Rolle | Aufgaben | Status |
|---|---|---|
| Administrator | Systemverwaltung, Vereine, Benutzer, Rollen, Stammdaten (Wettkampfklassen) | ✅ (Basis vorhanden) |
| Sportleiter (je Verein, 1..n Personen) | Turniere seines Vereins anlegen (Ausschreibungs-PDF hochladen), Anmeldungen verwalten, Exporte. **Hat einen Account.** | ✅ |
| Ergebniserfasser | **Ein zentraler Anwender** pro Turnier erfasst alle Ergebnisse. Später ggf. erweiterbar (z. B. Erfassung je Scheibe) | ✅ |
| Teilnehmer / Schütze | Meldet sich selbst an. **Kein Account**, Zugang per E-Mail-Link | ✅ |
| Öffentlichkeit | **Ergebnislisten ohne Login einsehbar** (Turnierliste 💡 ebenso) | ✅ |

- ✅ Am Anfang sind Sportleiter und Ergebniserfasser **dieselbe Person**: Jeder Sportleiter des Ausrichters darf Ergebnisse erfassen.
  Eine eigene Rolle „Ergebniserfasser“ je Turnier kann später dazukommen.

### 2.1 Zugang / Login ✅
- **Teilnehmer:** kein Registrieren, kein Passwort. Der Teilnehmer gibt seine E-Mail-Adresse ein und erhält einen **Anmeldelink per E-Mail**
  (Magic Link). Über den Link kann er sich zu Turnieren anmelden und seine Anmeldungen sehen.
- **Sportleiter:** hat einen **Account** (Selbstregistrierung mit Vereinsanlage, Einladung durch einen Sportleiter oder Anlage durch den Administrator). Login in **zwei Schritten**:
  1. Benutzername/E-Mail + **Passwort**
  2. **6-stelliger Anmeldecode per E-Mail** (5 Minuten gültig) als zweiter Faktor, wie in Bennu; wahlweise Authenticator-App (TOTP).
     „Code erneut senden“ höchstens dreimal je Anmeldung, nach drei falschen Eingaben neu anmelden. Der früher geplante Anmeldelink entfällt
     (2026-12-13).
  - Nach 10 Fehlversuchen beim Passwort ist die Anmeldung von dieser Internetadresse (IP) 15 Minuten gesperrt. Groß-/Kleinschreibung des
    Benutzernamens ist egal.
- ✅ **Passwort vergessen** (2026-12-13, Sportleiter und Administratoren): Benutzername oder E-Mail-Adresse eingeben → Link per E-Mail (1 Stunde,
  einmalig) → neues Passwort. Die Seite verrät nicht, ob es ein Konto gibt. Danach sind alle Sitzungen beendet, und es geht eine Hinweismail raus.
  Der zweite Faktor bleibt nötig.
- ✅ Eine E-Mail-Adresse darf mehrere Teilnehmer anmelden (siehe 3.3.1).
- ✅ Der Melder kann seine Anmeldungen bis zum Meldeschluss stornieren, danach nur der Sportleiter des Ausrichters
  (siehe [02a-datenmodell.md](02a-datenmodell.md), 4.3).

- ✅ Die Rolle *Sportleiter* ist **vereinsgebunden**: Ein Benutzer ist Sportleiter für einen oder mehrere bestimmte Vereine, nicht global.
- ❓ Kann ein Sportleiter Mitglieder seines Vereins zu Turnieren **anderer** Vereine anmelden?

## 3. Fachliche Bereiche

### 3.1 Vereine
- ✅ Mehrere Vereine im System
- ✅ Vereinsverwaltung wie im Liga-Programm Bennu (umgesetzt 2026-12-03):
  - **Selbstregistrierung:** Ein neuer Benutzer legt bei der Registrierung seinen Verein an (Name, Region, Vereinsnummer) und wird dessen Sportleiter. Schutz durch Captcha (Proof-of-Work), Honeypot und Rate-Limit. Nur wenn `ALLOW_REGISTRATION=True`.
  - **Einladung:** Ein Sportleiter lädt weitere Sportleiter per E-Mail ein (Link 7 Tage gültig). Bestehende Benutzer werden direkt zugeordnet.
  - **Pflege:** Sportleiter pflegen Website, E-Mail, Gründungsjahr, Beschreibung und Logo ihres Vereins. Name, Kennung und Region ändert nur der Administrator.
  - Der Administrator kann Vereine anlegen und löschen.
- ✅ Vereine hängen an einer Region (Verbandshierarchie). Vereinskennung = Regionskürzel + Vereinsnummer (siehe 02a, 3.1).

### 3.2 Turnier / Ausschreibung
- ✅ Der Sportleiter legt ein Turnier an, indem er die **Ausschreibung als PDF** hochlädt.
- ✅ Der PDF-Text wird **textbasiert über Schlüsselbegriffe** ausgewertet (ohne KI). Automatisch vorbelegt werden in Version 1:
  - **Termin** (Turnierdatum, ggf. mehrere Tage)
  - **Anmeldeschluss / Deadline** (Meldeschluss)
  - **Ort** / Austragungsstätte
  - 💡 wenn einfach möglich: Turniername, Wettkampf (steht meist im Titel, z. B. „WA Halle“)
  - Startgeld **nicht**: Es ist in den Beispielen oft je Klasse verschieden.
  - später ggf.: angebotene Klassen (die Beispiele enthalten Tabellen mit Klassennummern), Teilnehmerlimit, Kontakt, Zeitplan
  - Auswertung der Beispiele: siehe 02, Abschnitt 3.1
- ✅ **Turnierart** (2026-12-13): Neben normalen Turnieren werden auch **Liga-Wettkämpfe** und **Vereinsmeisterschaften** als Turnier angelegt.
  So können sich alle Interessierten auf demselben Weg anmelden.
  - **Liga:** Die Anmeldung im System ist eine **Interessenbekundung**. Die tatsächliche Meldung zur Liga (Mannschaftsaufstellung im
    Liga-System) macht der Sportleiter **außerhalb** des Systems. 💡 Eine Liga-Saison mit mehreren Wettkampftagen ist **ein** Turnier
    (Termin = erster bis letzter Wettkampftag). Ergebnisse werden für Ligen nicht erfasst (sie liegen im Liga-System).
  - **Vereinsmeisterschaft:** Termin ist oft ein **Zeitraum** („ab sofort bis zum 20.11.2026“, geschossen im Training).
    Die Ergebnisse werden **im System erfasst**. Sie sind die **Freigabe zur Weitermeldung** zur Kreismeisterschaft (siehe 3.3 und 3.5).
  - Die Vorbelegung aus dem PDF schlägt die Turnierart vor (Titel enthält „Liga“ bzw. „Vereinsmeisterschaft“).
- 💡 Die erkannten Werte werden dem Sportleiter als **vorausgefülltes Formular** angezeigt. Er prüft, korrigiert und speichert sie. Ohne diese Bestätigung wird nichts veröffentlicht.
- ✅ Das Original-PDF bleibt am Turnier gespeichert und kann heruntergeladen werden.
- ✅ **PDF neben dem Formular** (2026-12-13): Beim **Anlegen und Bearbeiten des Turniers** wird die Ausschreibung **neben den Eingabefeldern**
  angezeigt. So kann der Sportleiter die vorbelegten Werte direkt mit dem Original vergleichen. Auf schmalen Bildschirmen (Handy)
  stehen PDF und Formular untereinander oder das PDF ist über einen Umschalter erreichbar.
- ✅ **Aufbau der Turniermaske** (2026-12-13): gegliedert nach Aufgaben in vier Reiter.
  - **Übersicht** (Startansicht bestehender Turniere): Status mit Checkliste „bereit zum Veröffentlichen“, Anmeldelink, Kurzfassung der
    Einstellungen. Nur hier wird der Status geändert (veröffentlichen, zurück auf Entwurf, absagen, wieder öffnen).
  - **Grunddaten** mit der Ausschreibung daneben, **Klassen & Wertung** (mit Weitermeldung und Ergebniswerten),
    **Anmeldung** (öffentlich, Mehrfachstart, Schießzettel, Gebühr).
  - Gespeichert wird immer das ganze Formular. Ungespeicherte Änderungen werden angezeigt, vor dem Verlassen der Seite wird gewarnt. Beim
    Veröffentlichen werden sie mitgespeichert. Nur das Hochladen und Entfernen der Ausschreibung wirkt sofort.
  - Beim Absagen werden die Melder **nicht automatisch** benachrichtigt; der Dialog weist darauf hin. ❓ Soll es dafür eine Mail geben?
- ✅ **Veröffentlichen und Anmeldelink** (2026-12-13): Ein neues Turnier ist ein **Entwurf** und für Teilnehmer nicht sichtbar.
  Der Sportleiter veröffentlicht es mit einem Klick. Danach zeigt die Turniermaske den **Link zur Anmeldung** als Text (mit Kopieren)
  und als **QR-Code** (Download als PNG und als SVG für den Druck), z. B. für Mail, Vereinsseite oder Aushang.
  Der Link führt direkt zum Anmeldeformular des Turniers.
- ✅ **Öffentlich ja/nein** (2026-12-13): Ein Turnier ist entweder **öffentlich** (steht in der Turnierliste und im Kalender auf der
  Startseite, Schützen melden sich darüber an) oder **nicht öffentlich** (nur über den Anmeldelink bzw. QR-Code erreichbar, z. B. für
  Vereinsmeisterschaften). Vorbelegt ist „öffentlich“, bei neuen Vereinsmeisterschaften „nicht öffentlich“.
- ❓ Welche Felder sind Pflicht? Was passiert, wenn die Erkennung scheitert (gescanntes Bild-PDF)? Vorschlag: manuelle Eingabe.

### 3.3 Anmeldung
- ✅ Teilnehmer werden zu einem Turnier angemeldet, jeweils mit **genau einer Wettkampfklasse**.
- ✅ Anmeldung nur bis zum Meldeschluss möglich, danach nur noch durch den Sportleiter des Ausrichters (Nachmeldung).
- ✅ Der Teilnehmer meldet sich **selbst** an (nach Login per E-Mail-Link). Das ist der Hauptzweck des Systems.
- ✅ **Sammelmeldung** ist ebenfalls möglich: Eine Person (z. B. Vereinssportleiter, Trainer, Eltern) meldet unter ihrer E-Mail
  mehrere Schützen an. Das entspricht Fall A in 3.3.1 („Meine Schützen“) und braucht keine eigene Funktion.
  Damit sind auch Meisterschaften abgedeckt, bei denen der Verein meldet.
- ✅ **Nachmeldung** (2026-12-13): Der Sportleiter des Ausrichters kann bei einem veröffentlichten Turnier selbst Teilnehmer erfassen
  (z. B. Meldungen auf Papier), auch nach dem Meldeschluss.
  - Es gelten dieselben Pflichtangaben und Regeln wie bei der Selbstanmeldung (Mitgliedsnummer, Klasse, Dublette, Mehrfachstart, Gebühr).
  - 💡 Die Nachmeldung ist **sofort bestätigt**. Schießzettel und Zahlung sind keine Voraussetzung; die Gebühr wird ausgewiesen und kann als
    bezahlt markiert werden.
  - 💡 Die E-Mail-Adresse des Melders ist optional. Ohne Adresse werden keine Mails verschickt.
  - Der Sportleiter bestätigt, dass die Einwilligung zur Veröffentlichung vorliegt.
  - Ist der Schütze schon bekannt, werden seine gespeicherten Daten weder angezeigt noch geändert.
- ✅ **Storno durch den Sportleiter** (2026-12-13): jederzeit, auch nach dem Meldeschluss. 💡 Der Melder wird per Mail informiert
  (anpassbarer Text). Ein Storno lässt sich nicht zurücknehmen, der Schütze kann aber neu gemeldet werden.
- ✅ **PDF neben dem Formular** (2026-12-13): Auch bei der **Anmeldung eines Schützen** wird die Ausschreibung des Turniers **neben den
  Eingabefeldern** angezeigt. Der Melder sieht so Klassen, Startzeiten, Startgeld und Bedingungen, ohne die Seite zu verlassen.
  Das gilt ebenso für die Nachmeldung durch den Sportleiter. Ohne hochgeladenes PDF entfällt die Anzeige.
- ✅ Teilnehmerdaten: **Landesverband + Mitgliedsnummer** (Pflicht), Nachname, Vorname, **Geburtsjahr** (kein Geburtsdatum), Geschlecht, Verein
- ✅ **Weitermeldung** (2026-12-13): Bei der Anmeldung zu einer Vereinsmeisterschaft gibt der Melder je Start an, ob der Schütze
  zur **Kreismeisterschaft weitergemeldet** werden möchte (Attribut „Weitermeldung“). Das Häkchen erscheint nur bei Turnieren, die eine
  Weitermeldung vorsehen. Die Weitermeldung wird erst durch das erfasste Ergebnis freigegeben (siehe 3.5).
  - ❓ Gibt es eine Weitermeldung auch von der Kreis- zur Landesmeisterschaft im System? (Die Kreis-Ausschreibungen sprechen von
    „Weitermeldung“ zur LM, z. B. „Vollscheibe … ohne Weitermeldung“.) Vorschlag: gleiches Attribut, an jedem Turnier einschaltbar.
  - ✅ Weitermeldung je Klasse (2026-12-13): Ausschreibungen schließen sie teils für einzelne Klassen aus („Vollscheibe … nicht zur
    Landesmeisterschaft“). Das decken **eigene Klassen** mit „Weitermeldung möglich ja/nein“ ab (3.4).
  - ✅ Die Kreismeldung Stuttgart verlangt Auflagentyp und komplettes Geburtsdatum. **Entschieden (2026-12-13): Es wird nur das
    Geburtsjahr erfasst**, auch für die Weitermeldung. Die Weitermeldeliste enthält das Geburtsjahr, kein Geburtsdatum.
    Den Auflagentyp kann sie aus den Stammdaten angeben (Entfernung/Auflage je Klasse, siehe 3.3.3).

#### 3.3.1 Mehrfachmeldungen ✅ Konzept bestätigt

Es gibt drei Fälle, die das System auseinanderhalten muss:

| Fall | Beispiel | Erlaubt? |
|---|---|---|
| A: Eine E-Mail meldet **mehrere Personen** | Eltern melden zwei Kinder | ✅ ja |
| B: **Eine Person** startet mehrfach, aber **verschieden** | Gleicher Schütze mit Recurve und mit Blankbogen (zwei Disziplinen) | ✅ ja, wenn das Turnier es zulässt |
| C: **Eine Person** ist **doppelt mit derselben Klasse** gemeldet | Versehentlich zweimal abgeschickt, oder Schütze und Vater melden ihn beide an | ❌ Dublette |

Lösungsidee: **Melder** und **Starter** trennen und „Person“ von „Start“ unterscheiden.
- **Melder** = die E-Mail-Adresse, mit der jemand eingeloggt ist. Sie ist nur Kontakt, nicht die Identität des Schützen.
- ✅ **Schütze (Person)** wird eindeutig über **Landesverband + Mitgliedsnummer** erkannt. Beides ist bei der Anmeldung Pflicht.
- ✅ **Schützen aus anderen Landesverbänden** dürfen sich anmelden. Auch sie brauchen die **Mitgliedsnummer ihres Landesverbands**.
  Ohne Mitgliedsnummer ist keine Anmeldung möglich, weil der Schütze sonst **nicht versichert** ist.
- ✅ Zusätzlich wird nur das **Geburtsjahr** erfasst, nicht das Geburtsdatum (Datensparsamkeit). Es reicht für die Wettkampfklasse.
- 💡 Die Landesverbände sind eine Stammdatenliste (Admin-pflegbar), vorbelegt mit WSV. Weitere kommen bei Bedarf dazu (z. B. SBSV, BSSB …).
  Standard im Formular ist WSV.
- 💡 Hinweistext im Formular: „Die Mitgliedsnummer ist Voraussetzung für den Versicherungsschutz.“
- ✅ Format der **WSV**-Mitgliedsnummer: **nur Ziffern, ca. 12–16 Stellen**. Sie ist nicht identisch mit der 8-stelligen
  Schützenausweisnummer aus dem WSV-Antrag.
  - Eingabeprüfung: nur Ziffern, Länge 12–16. Die Grenzen sind konfigurierbar, bis die genaue Länge bekannt ist.
  - Leerzeichen, Punkte und Bindestriche werden beim Eingeben entfernt, z. B. bei kopierten Nummern.
  - Gespeichert wird sie als Text, nicht als Zahl, damit führende Nullen erhalten bleiben.
  - ✅ Die Nummer steht auf dem **Schützenausweis**. Hilfetext im Formular: „Die Mitgliedsnummer finden Sie auf Ihrem Schützenausweis.“
  - Die Formatprüfung ist **je Landesverband** hinterlegt. Für unbekannte Formate anderer Verbände gilt nur: nicht leer, 4–20 Zeichen,
    Ziffern und Buchstaben.
  - ✅ Die Nummer hat **keine innere Struktur** und keine Prüfziffer. Geprüft wird nur das Format (Ziffern, Länge).
    Tippfehler lassen sich deshalb nur über die Dublettenhinweise erkennen (Nummer passt nicht zu Name/Jahrgang).
- **Start** = Person + Disziplin + Wettkampfklasse in einem Turnier.
- Regeln:
  - Fall A ist der Normalfall. Unter einer E-Mail hängt eine Liste „Meine Schützen“, die auch für spätere Turniere wiederverwendbar ist.
    Eltern legen ihre Kinder einmal an und wählen sie danach nur noch aus.
  - Fall B: Gleiche Person, aber andere Klasse bzw. Disziplin → erlaubt, wenn am Turnier „Mehrfachstart erlaubt“ gesetzt ist.
  - Fall C: Gleiche Person + gleiche Klasse im selben Turnier → wird **abgelehnt**, auch wenn die Meldung von einer anderen E-Mail kommt.
  - Gleiche Mitgliedsnummer (im selben Landesverband), aber abweichender Name oder Jahrgang → Hinweis (Tippfehler bei Nummer oder Name?).
  - Gleicher Name + Jahrgang, aber andere Mitgliedsnummer → Hinweis an den Sportleiter in der Teilnehmerliste,
    keine automatische Ablehnung.
- ✅ Begriffe: **Wettkampf** = 3D, Feldbogen, Halle, WA im Freien. **Disziplin** = Recurve, Compound, Blankbogen, Langbogen, Traditionell.
- ✅ Der **Wettkampf** gehört zum **Turnier** (ein Turnier = genau ein Wettkampf). Die **Disziplin** gehört zum **Start**.
  Finden Halle und 3D am selben Wochenende statt, sind das im System zwei Turniere.

#### 3.3.2 Eingangsvoraussetzungen für die Anmeldung ✅ (2026-12-13)

Ein Turnier kann **Eingangsvoraussetzungen** haben. Der Sportleiter legt am Turnier fest, welche gelten: keine, eine oder beide.

| Voraussetzung | Teilnehmer | Sportleiter |
|---|---|---|
| **Dokument** | lädt bei der Anmeldung ein Dokument hoch | prüft das Dokument: **akzeptieren** oder **ablehnen**. Bei Ablehnung geht eine **Info an den Teilnehmer** (mit Begründung) |
| **Gebühr** | entrichtet die Gebühr (Zahlung außerhalb des Systems, z. B. Überweisung mit Verwendungszweck) | **bestätigt den Zahlungseingang** im System |

- Ohne Eingangsvoraussetzung ist die Anmeldung wie bisher sofort gültig.
- Mit Eingangsvoraussetzungen ist die Anmeldung zunächst **vorläufig**. Der Teilnehmer erhält eine Eingangsbestätigung mit dem Hinweis,
  was noch fehlt (bei Gebühr mit Betrag und Verwendungszweck).
- Sind **alle** geforderten Voraussetzungen erfüllt (Dokument akzeptiert **und/oder** Zahlung bestätigt, Reihenfolge egal), geht eine
  E-Mail **„Finale Bestätigung der Anmeldung“** an den Teilnehmer. Erst dann ist die Anmeldung bestätigt.
- „Teilnehmer“ meint hier die E-Mail-Adresse des Melders. Bei einer Sammelmeldung bekommt der Melder die Mails je Start.
- In der Teilnehmerliste und im Export sieht der Sportleiter je Start den Stand: vorläufig / Dokument offen / Dokument abgelehnt /
  Zahlung offen / bestätigt / abgelehnt. 💡 Eine Filteransicht „zu prüfen“ zeigt offene Dokumente und offene Zahlungen.
- Online-Zahlung ist **nicht** vorgesehen. Das System zahlt nichts ein und gleicht keine Konten ab.

**Dokumente** ✅
- Ein Dokument ist ein **Schießzettel**: als **Bild** (Foto, z. B. JPG/PNG/HEIC vom Handy) oder als **PDF** (Scan).
  💡 Größenlimit z. B. 10 MB; der Sportleiter sieht das Dokument direkt im Browser.
- Der Teilnehmer kann das Dokument jederzeit bis zum Meldeschluss **austauschen bzw. erneut hochladen**, auch nach einer Ablehnung.
  Ein neues Dokument setzt die Prüfung wieder auf „offen“. 💡 Es wird nur das aktuelle Dokument aufbewahrt.
- Liegt **bis zum Meldeschluss kein gültiges Dokument** vor, wird die Anmeldung **abgelehnt**. Der Teilnehmer erhält eine Info.
- ✅ **Keine datenschutzsensiblen Dokumente**: Das System ist nur für Schießzettel gedacht, nicht für Atteste, Ausweise o. Ä.
  Beim Upload weist ein Hinweistext darauf hin.
- 💡 Bei Vereinsmeisterschaften ist der Schießzettel gleichzeitig der Ergebnisnachweis. Der Sportleiter kann das Ergebnis direkt
  neben dem Dokument erfassen (vgl. Anzeige der Ausschreibung neben dem Formular in 3.2).

**Gebühren** ✅
- Die Gebühr kann sich unterscheiden nach
  - **Klassengruppe**: **Jugend** = Schüler, Jugend, Junioren; **Erwachsene** = alle anderen (Herren/Damen, Master, Senioren).
    Das System ermittelt die Gruppe aus der Wettkampfklasse.
  - **Zugehörigkeit**, z. B. Kreismitglied / extern oder Vereinsmitglied / extern. Die Zugehörigkeit **wählt der Melder** bei der Anmeldung
    aus den Möglichkeiten, die der Sportleiter am Turnier angelegt hat.
- Der Sportleiter pflegt am Turnier eine **Gebührentabelle** (Klassengruppe × Zugehörigkeit → Betrag). Das System ermittelt bei der
  Anmeldung den Betrag und nennt ihn in der Eingangsbestätigung.
- ✅ **Gebühr 0 €** (2026-12-13), z. B. für Vereinsmitglieder: Für diese Anmeldung **entfällt die Überweisung** als Voraussetzung
  (kein Verwendungszweck, keine Zahlungsbestätigung, keine Ablehnung wegen fehlender Zahlung). Ist sonst nichts offen, ist die Anmeldung
  sofort bestätigt.
- **Sammelmeldung:** Der Betrag wird **je Teilnehmer** ausgewiesen (dazu die Summe als Hinweis).
- Ist die Gebühr **bis zum Meldeschluss nicht entrichtet** (Zahlungseingang nicht bestätigt), wird die Anmeldung **abgelehnt**.
  Der Teilnehmer erhält eine Info.
- Option am Turnier **„Gebühr kann vor Ort entrichtet werden“**: Dann ist die Gebühr keine Eingangsvoraussetzung. Die Anmeldung ist
  ohne vorläufigen Zwischenschritt **gleich fix** (sofern kein Dokument gefordert ist). Der Betrag wird trotzdem ausgewiesen.
- **Keine Erstattung** in der ersten Version. Storniert ein Teilnehmer nach der Zahlung, wird nichts im System vermerkt.

**Meldeschluss und Startliste** ✅
- Bis zum Meldeschluss erscheinen **vorläufige Anmeldungen** in der Start-/Teilnehmerliste (als vorläufig markiert).
- Zum Meldeschluss wird abgelehnt, wenn kein Dokument vorliegt, das Dokument abgelehnt ist oder die Gebühr nicht bestätigt ist.
- Ein hochgeladenes, aber **noch nicht geprüftes Dokument gilt als gültig** und führt nicht zur Ablehnung.
- Nach dem Meldeschluss kann der Sportleiter ein Dokument **nicht mehr ablehnen**. Eine späte Ablehnung wäre für den Teilnehmer
  benachteiligend, weil er nicht mehr reagieren kann. Die Prüfung muss also vor dem Meldeschluss erfolgen.
- **Erinnerungsmail an den Sportleiter** einige Tage vor dem Meldeschluss (💡 Vorschlag: 3 Tage), wenn noch ungeprüfte Dokumente oder
  unbestätigte Zahlungen offen sind. Die Mail nennt die Anzahl und verlinkt die Ansicht „zu prüfen“.

**Mailtexte anpassen** ✅ (2026-12-13)
- Die Mails an den Melder (Eingang bestätigt, Eingang vorläufig, Finale Bestätigung, Schießzettel abgelehnt, Anmeldung abgelehnt,
  Storno durch den Ausrichter)
  haben **anpassbare Texte**: Betreff, Einleitung und Schlusstext. Vorbelegt sind die bisherigen Texte als Standard.
- Der Sportleiter pflegt die Texte **je Verein** (Vereinsseite) und kann sie **je Turnier** überschreiben (Turnier → „Mailtexte“).
  Reihenfolge: Turniertext → Vereinstext → Standard. Eigene Texte lassen sich wieder entfernen.
- Platzhalter: `{vorname}`, `{nachname}`, `{turnier}`, `{termin}`, `{ort}`, `{meldeschluss}`, `{anmeldenummer}`, `{klasse}`,
  `{gebuehr}`, `{ausrichter}`. Format: Leerzeile = Absatz, `**fett**`. Unbekannte Platzhalter werden beim Speichern abgelehnt.
- **Pflichtangaben fügt das System immer selbst ein** (Anmeldedaten, offene Punkte, Zahlungshinweis mit Verwendungszweck, Begründungen,
  Links). Sie können nicht versehentlich gelöscht werden.
- Vorschau mit Beispieldaten vor dem Speichern. Die Erinnerungsmail an den Sportleiter ist nicht anpassbar.

**Zahlungszuordnung** ✅
- Das System speichert **keine Bankdaten** (keine IBAN, kein Kontoinhaber). Wohin gezahlt wird, steht in der Ausschreibung
  (die bei der Anmeldung neben dem Formular angezeigt wird, siehe 3.3).
- Die Eingangsbestätigung nennt einen **Verwendungszweck** aus Turnierbezeichnung und Anmeldenummer (💡 z. B. „VM Halle 2027 – A-0042“).
  Bei einer Sammelmeldung eine Anmeldenummer je Teilnehmer.
- Der Sportleiter gleicht den Zahlungseingang **manuell** über Verwendungszweck bzw. Anmeldenummer ab. Die Anmeldenummer ist in der
  Teilnehmerliste suchbar.

### 3.3.3 Sortierung der Teilnehmerliste nach Entfernung und Auflage ✅ (2026-12-13)
- Hintergrund: In der Klassentabelle stehen je Wettkampf **Entfernung** und **Auflagengröße**. Auf eine
  Scheibe kommen bis zu vier Schützen:
  - **Ganze Auflagen ab 60 cm** (60, 80, 122 cm): Alle schießen **gemeinsam auf dieselbe Auflage**, unabhängig von der Entfernung.
  - **40-cm-Auflagen und Spots:** vier Auflagen auf der Scheibe, eine je Schütze. Das gilt auch für den Sonderfall **Compound 50 m** mit
    80er Spots (6 Ringe).
- Die Teilnehmerliste ist so sortiert, dass sich die Scheibeneinteilung direkt ablesen lässt:
  1. **Entfernung**, kurze Distanzen zuerst
  2. innerhalb der Entfernung die **Auflage** (💡 große Auflagen zuerst: 122 cm → 80 cm → 60 cm → 40 cm → Spots; bei gleicher Größe die
     ganze Auflage vor dem Spot)
  3. innerhalb der Auflage die **Altersklasse** (Schüler C … Senioren), dann Klassennummer und Name
- Jede Gruppe (gleiche Entfernung + Auflage) bekommt in der Liste eine Überschrift mit der Anzahl der Schützen.
- Entfernung und Auflage hängen vom **Wettkampf des Turniers** ab (Halle, WA im Freien). 💡 Bei **Feldbogen** und **3D** gibt es keine
  Auflagen, dort wird stattdessen nach **Pflock** (gelb → blau → rot, mit Entfernungsbereich) gruppiert.
- Zusammengelegte Klassen („bXXX“, z. B. Compound-Junioren bei Herren/Damen) schießen wie die Zielklasse und stehen dort.
  Die Liste zeigt den Hinweis „gewertet bei …“.
- Turniere ohne Wettkampf oder Klassen ohne Angabe stehen am Ende in einer Gruppe „Ohne Angabe“.
- ✅ Der Excel-Export der Teilnehmerliste verwendet dieselbe Reihenfolge (2026-12-13).
- ✅ **Scheibennummer im Excel-Export** (2026-12-13): Spalten „Scheibe“ (1, 2, 3 …) und 💡 „Position“ (A–D), dazu „Auflage
  gemeinsam“ (ja/nein nach der Regel oben). Höchstens vier Schützen je Scheibe, bei
  neuer Entfernung oder Auflage beginnt eine neue Scheibe. Die Einteilung wird beim Export berechnet und nicht gespeichert; nach weiteren
  Anmeldungen oder Stornos verschiebt sie sich. Feldbogen, 3D und Klassen ohne Angabe bekommen keine Nummer. In der Ergebnisliste
  stehen die Spalten nicht.

### 3.4 Wettkampfklassen ✅
- Grundlage: **WSV-Jahrgangsstufen Bogen, Sportjahr 2027** (siehe [01a-wettkampfklassen-2027.md](01a-wettkampfklassen-2027.md))
- Eine Klasse ergibt sich aus **Disziplin × Altersklasse (× Geschlecht)**. Die Altersklasse folgt aus dem **Geburtsjahrgang** und dem **Sportjahr** des Turniers.
- **Sportjahr:** Das Sportjahr 2027 gilt ab 1.10.2026. Ein Turnier am 15.11.2026 fällt also ins Sportjahr 2027.
- ✅ Das System **ermittelt die Klasse** aus Jahrgang, Geschlecht, Disziplin und der Höhermeldung des Schützen (siehe 4.1 und [01b-hoehermeldung.md](01b-hoehermeldung.md)).
- ✅ Für die **Höhermeldung** gelten die Regeln des DSB (SpO 0.7.1.1).
- ✅ **Zugelassene Klassen je Turnier** (2026-12-13, ersetzt „keine Auswahl angebotener Klassen“): In der Turniermaske sind **alle
  WSV-Klassen vorbelegt** (mit Jahrgängen zum Sportjahr und Entfernung/Auflage zum Wettkampf). Der Sportleiter kann einzelne Klassen
  **abwählen**. Ist die ermittelte Klasse eines Schützen abgewählt, ist **keine Anmeldung** in dieser Disziplin möglich (keine
  Ausweichregel R9/R10), außer über eine eigene Klasse.
- ✅ **Eigene Klassen** (2026-12-13), z. B. „40er Vollscheibe ohne Weitermeldung an die LM“: **Wahlklasse auf Basis von WSV-Klassen**.
  Der Sportleiter wählt die Basisklassen und gibt Bezeichnung, Entfernung, Auflage bzw. Pflock und „Weitermeldung möglich ja/nein“ an.
  Wer in einer Basisklasse ist, wählt bei der Anmeldung zwischen WSV-Klasse (vorausgewählt) und eigener Klasse. Die Gebühr richtet sich
  nach der WSV-Klasse (Jugend/Erwachsene). In der Teilnehmerliste wird die eigene Klasse mit ihrer Entfernung/Auflage eingeteilt.
- ✅ **Vorlagen je Verein:** Eigene Klassen merkt sich das System beim Speichern als Vorlage des ausrichtenden Vereins. Beim nächsten
  Turnier übernimmt der Sportleiter sie per „Aus Vorlage“, statt sie neu zu erfassen. Vorlagen können gelöscht werden.
  Eine eigene Klasse mit Anmeldungen kann im Turnier nicht entfernt werden.
- ✅ **Klassen sind altersabhängig, nicht jahresabhängig** (2026-12-13): Jede Altersklasse hat feste Altersgrenzen (Schüler C bis 10,
  Schüler B 11–12, Schüler A 13–14, Jugend 15–17, Junioren 18–20, Herren/Damen 21–49, Master 50–65, Senioren ab 66).
  Die **Jahrgänge** einer Klasse ergeben sich daraus für jedes Sportjahr neu (Alter = Sportjahr − Jahrgang).
- ✅ **Referenz ist das Sportjahr des Turniers.** Es wird in der Turniermaske aus dem Termin **vorbelegt** (Beginn 1. Oktober) und ist
  **editierbar**, weil es Turniere gibt, die schon zum folgenden Sportjahr zählen. Ein Schütze kann so in einem Turnier im Oktober 2026
  (Sportjahr 2027) schon in der nächsthöheren Klasse starten als im September 2026.
- ✅ Die Klassen sind als Stammdaten angelegt (Seite „Wettkampfklassen“ unter Verwaltung, Jahrgänge je Sportjahr).
  Klassen haben **keine Gültigkeit**: Alle Klassen gelten in jedem Sportjahr.
- ✅ **Klassentabelle ersetzt das PDF „WSV-Jahrgangsstufen“** (2026-12-13): Öffentliche Seite `/klassen` im Aufbau des PDFs. Je Disziplin
  die Klassen mit Jahrgängen zum gewählten Sportjahr, je Wettkampf (Freien, Halle, Feld, 3D) „bis Meisterschaft“, Pfeile, Entfernung,
  Auflage bzw. Pflock und Mannschaft, Regelwerksverweis im Spaltenkopf, Legende und Hinweise. Filter nach Disziplin und Wettkampf,
  Druck im Querformat. m/w-Jugendklassen mit gleichen Angaben stehen wie im PDF in einer Zeile („24/25 Schüler C m+w“).
  Nicht übernommen: die farbige Markierung „neu ab Sportjahr 2027“ und jahresbezogene Randnotizen des Verbands.

### 3.5 Ergebniserfassung ✅
- Je Anmeldung **ein Ergebnis**, bestehend aus **einem Wert**, optional einem **zweiten Wert**.
- ✅ Der Normalfall ist **ein Wert** (Ringzahl).
- ✅ Der zweite Wert ist für spätere **kombinierte Wettbewerbe** gedacht, z. B. **Bogenschießen + Laufen** (Ringzahl + Zeit).
  Er ist also nicht der zweite Durchgang. Er kann eine **andere Art** von Wert sein.
- ✅ Deshalb ist am Turnier je Wert konfigurierbar (nach dem ersten erfassten Ergebnis ist der Typ gesperrt):
  - Bezeichnung (z. B. „Ringe“, „Laufzeit“)
  - Typ: **Punkte** (Ganzzahl, höher = besser) oder **Zeit** (mm:ss bzw. hh:mm:ss, niedriger = besser)
  - Standard: nur Wert 1 = „Ringe“, Typ Punkte
- ❓ Wie wird bei kombinierten Wettbewerben gewertet (z. B. Zeitzuschlag je Fehlschuss, Punkte-Umrechnung)?
  Vorschlag für Version 1: Rangliste nach Wert 1, Wert 2 als Stichkriterium bzw. nur zur Anzeige.
  Eine echte Kombinationsformel kommt später, wenn ein konkreter Wettbewerb ansteht.
- **Ein zentraler Anwender** erfasst alle Ergebnisse eines Turniers, z. B. am Auswertungstisch nach Abgabe der Schießzettel.
- ✅ **Erfassungsmaske** (umgesetzt 2026-12-13, Turnier → „Ergebnisse“): Tabelle mit einer Zeile je aktivem Start, sortiert wie die
  Teilnehmerliste oder nach Name. Die Eingabetaste springt zum nächsten Schützen, Tab zum nächsten Wert. Ein vorhandener Schießzettel lässt sich
  aus der Zeile öffnen. Bei Ligen gibt es keine Erfassung.
- ✅ **Freigabe** (2026-12-13): erst **nach dem Meldeschluss** und nur, wenn jeder aktive Start ein Ergebnis oder einen Status hat. Offene Starts
  lassen sich gemeinsam auf „nicht angetreten“ setzen. Nach der Freigabe sind Ergebnisse und Storno gesperrt; zum Korrigieren nimmt der
  Sportleiter die Freigabe zurück (die Liste ist dann nicht mehr öffentlich).
- ✅ Bei **Vereinsmeisterschaften** ist das erfasste Ergebnis die **Freigabe zur Weitermeldung**: Weitergemeldet werden Starts mit
  Häkchen „Weitermeldung“ und Ergebnisstatus OK, sobald der Sportleiter die Ergebnisse freigibt.
  ✅ Eine **Mindestringzahl gibt es nicht** (2026-12-13): Jedes gewertete Ergebnis reicht.
- ✅ Status je Ergebnis: OK / nicht angetreten / disqualifiziert. Nicht angetretene und disqualifizierte Schützen stehen ohne Platz
  am Ende ihrer Klasse (siehe 02a, 3.5 und 4.4).

### 3.6 Auswertung
- ✅ Rangliste je Wettkampfklasse, sortiert nach Wert 1 (Richtung je nach Typ), bei Gleichstand nach Wert 2, sonst gleicher Platz
  (z. B. 1, 2, 2, 4). Ausgearbeitet in 02a, 4.4.
- ✅ Ergebnislisten sind **öffentlich ohne Login** sichtbar: Übersicht `/ergebnisse` (nur öffentliche Turniere), je Turnier
  `/turniere/{id}/ergebnisse` (nicht öffentliche Turniere nur über den Link). Liste und Kalender führen nach der Freigabe dorthin.
- ✅ **Zusammengelegte Klassen („bXXX“)** (2026-12-13) werden in der Rangliste **bei der Zielklasse** gewertet, z. B. Compound Junioren (140) bei
  110/111. Die Zuordnung steht in den Stammdaten (`ClassSetup.merged_into`).
- ✅ **Eigene Klassen** (2026-12-13): eigene Rangliste, darin **getrennt je WSV-Basisklasse**. So werden z. B. Herren und Senioren einer
  „40er Vollscheibe“ nicht gegeneinander gewertet.
- ✅ Öffentlich angezeigt werden nur: Platz, Name, Verein, Wettkampfklasse, Wert(e).
  **Nicht** öffentlich: Mitgliedsnummer, Geburtsjahr, E-Mail des Melders.
- ✅ Veröffentlichung erst, wenn der Sportleiter die Ergebnisse freigibt (Status „veröffentlicht“), nicht schon während der Erfassung.
- 💡 Bei der Anmeldung bestätigt der Melder per Checkbox, dass die Veröffentlichung von Start- und Ergebnislisten
  akzeptiert ist. Die Beispiel-Ausschreibungen enthalten genau diese Einwilligungsklausel.

### 3.7 Exporte ✅
- ✅ **Teilnehmerliste** als Excel-Datei, inkl. Wettkampfklasse (Nr. + Bezeichnung), umgesetzt 2026-12-13
- ✅ **Ergebnisliste** als Excel-Datei: wie die Teilnehmerliste, zusätzlich Wertung, Platz, Wert 1, ggf. Wert 2 und Ergebnisstatus (2026-12-13), Spaltenköpfe = konfigurierte Bezeichnungen
- ✅ **Weitermeldeliste** als Excel-Datei, erst nach der Freigabe, sortiert nach Wertung und Platz, ohne E-Mail des Melders (2026-12-13): alle freigegebenen Weitermeldungen mit Klasse und Ergebnis,
  für die Meldung an den Kreisbogenreferenten.
- ✅ Format `.xlsx`, **reine Daten** ohne Vorlage und ohne Formatierung. Es geht nur um die Daten.
- ✅ Eine Gesamtliste auf einem Tabellenblatt, eine Zeile je **aktivem** Start (ohne Stornierte und Abgelehnte), **sortiert wie die
  Teilnehmerliste** (Entfernung → Auflage → Altersklasse, 3.3.3).
  Spalten: Scheibe, Position, Auflage gemeinsam (nur Teilnehmerliste), Entfernung, Auflage/Pflock, Klasse-Nr., Klasse, Eigene Klasse, Gewertet bei, Disziplin, Landesverband, Mitgliedsnr., Nachname,
  Vorname, Jahrgang, Geschlecht, Verein, Höhermeldung, Weitermeldung, Anmeldenummer, Stand (bestätigt/vorläufig), Zugehörigkeit, Gebühr,
  Bezahlt, E-Mail Melder. Bei der Ergebnisliste zusätzlich: Wert 1, Wert 2, Platz.

### 3.8 Startseite ✅ (2026-12-13)

Die Startseite hat vier Bereiche, von oben nach unten:

**0. Öffentliche Turniere als Liste oder Kalender (für alle)** ✅ umgesetzt (2026-12-13)
- Alle **öffentlichen** veröffentlichten Turniere (3.2), umschaltbar zwischen **Liste** (anstehende, nach Datum) und **Monatskalender**
  (mehrtägige Turniere an jedem Tag). Klick führt zur Anmeldeseite. Die gewählte Ansicht merkt sich der Browser.

**1. Nächste Turniere (nur für angemeldete Benutzer)**
- Ganz oben stehen die **nächsten Turniere, nach Datum sortiert** (früheste zuerst). Ein Klick führt **direkt** zum Turnier.
- Es zählen nur Turniere, die noch nicht vorbei sind (Ende ≥ heute).
- Je Turnier: Datum, Bezeichnung, Ort, Meldeschluss.
- 💡 Was ein Benutzer sieht und wohin der Klick führt, hängt von der Rolle ab:

  | Rolle | Turniere | Klick führt zu |
  |---|---|---|
  | Sportleiter | Turniere **seiner Vereine**, auch Entwürfe (als Entwurf markiert) | Turniermaske; zusätzlich Link zur Teilnehmerliste mit Anzahl der Anmeldungen |
  | Administrator | alle Turniere | wie Sportleiter |
  | Melder (per E-Mail-Link angemeldet) | Turniere, zu denen er **Schützen angemeldet** hat | Anmeldeseite des Turniers (dort sieht er seine Anmeldungen und kann weitere Schützen anmelden) |

- 💡 Angezeigt werden die nächsten **5** Turniere. Über „Weitere anzeigen“ lassen sich die folgenden nachladen.
- 💡 Gibt es keine anstehenden Turniere, erscheint ein kurzer Hinweis mit Link zur Turnierliste (Melder) bzw. zu „Neues Turnier“ (Sportleiter).
- Besucher ohne Anmeldung sehen diesen Bereich nicht. Für sie gibt es die öffentliche Turnierliste.

**2. Kurzbeschreibung von Ibis (für alle)**
- Ein kurzer Text, was Ibis ist und kann. Er richtet sich vor allem an Besucher, die zum ersten Mal kommen.
- 💡 Inhalt (Vorschlag): Ibis ist die Plattform der Vereine für Bogenturniere. Vereine schreiben ihre Turniere mit der Ausschreibung aus.
  Schützen bzw. Melder melden sich **ohne Konto** per E-Mail-Link an, die Wettkampfklasse ermittelt das System automatisch.
  Die Ergebnisse werden zentral erfasst und veröffentlicht.
- Dazu zwei Schaltflächen: **„Turniere ansehen“** (öffentliche Turnierliste) und **„Meine Anmeldungen“** (Melder-Login).
- 💡 Der Text ist fest in der Anwendung hinterlegt (Deutsch und Englisch). Eine Pflege durch den Administrator ist für später denkbar.

**3. News (für alle, nach dem Vorbild von Bennu)**
- Kurze, datierte **Neuigkeiten**, z. B. neue Ausschreibungen, Änderungen in der Sportordnung, Hinweise zur Anwendung.
- Auf der Startseite stehen die **neuesten Beiträge** (💡 Standard: 3) mit Bild, Titel, Datum und kurzem Textauszug.
  Ein Klick öffnet den ganzen Beitrag. Über **„Alle News anzeigen“** geht es zur Übersicht aller Beiträge (neueste zuerst).
- Lesen ist **öffentlich ohne Login**.
- Ein Beitrag hat: **Titel**, **Text** (einfache Formatierung: Absätze, fett, kursiv, Zwischenüberschriften, Listen),
  **Veröffentlichungsdatum** (Standard heute) und ein optionales **Bild**. Ohne eigenes Bild wird das Ibis-Logo als Platzhalter gezeigt.
- Beiträge mit einem Datum in der **Zukunft** sind **geplant**. Sie erscheinen erst ab diesem Tag; bis dahin sieht sie nur die Verwaltung.
- ✅ Anlegen, Ändern und Löschen: **nur der Administrator** (wie bei Bennu). Sportleiter schreiben keine News. Eine Verwaltungsseite listet alle Beiträge mit Status
  „veröffentlicht“ bzw. „geplant“.
- Der Ersteller wird intern gespeichert, aber **nie öffentlich** angezeigt.
- Bilder: JPEG, PNG, WebP oder GIF, höchstens 2 MB. Das System prüft, dass es wirklich ein Bild ist.

### 3.9 Hilfeseiten ✅ (2026-12-13)
Für ungeübte Anwender, in einfacher Sprache mit nummerierten Schritten, Hinweisen und häufigen Fragen (Deutsch und Englisch).
- **Öffentlich** (`/hilfe`, im Menü): Anmeldung von Schützen, vorläufig/bestätigt, Storno, Registrierung eines Vereins, Einladung,
  Passwort vergessen.
- **Nur für angemeldete Benutzer** (`/hilfe/verwaltung`, im Benutzermenü und auf der Verwaltungsseite): Turnier anlegen und veröffentlichen,
  Anmeldungen prüfen, Excel-Exporte, Ergebnisse, Verein, eigenes Konto. Den Abschnitt zu Benutzern und Rollen sieht nur, wer Benutzer verwalten darf.
- Die Anleitungen nennen die Beschriftungen der Oberfläche wörtlich. Ändert sich ein Ablauf oder eine Beschriftung, wird die Hilfe mit angepasst.

## 3a. Erste Version (MVP) ✅

1. Anmeldung je Teilnehmer (inkl. Wettkampfklasse, Login per E-Mail-Link)
2. Export der Teilnehmerliste als Excel inkl. Wettkampfklassen
3. Zentrale Erfassung der Ergebnisse
4. Export der Ergebnisliste als Excel (Teilnehmerliste + Ergebnis)

Voraussetzungen dafür (implizit im MVP): Vereine, Sportleiter-Accounts, Turnier anlegen, Klassen-Stammdaten 2027.

✅ Zusätzlich in der ersten Version: **textbasierte Vorbelegung** der Turnierfelder aus der Ausschreibungs-PDF,
**ohne KI**, über Schlüsselbegriffe (Ort, Anmeldeschluss/Deadline, Termin …), siehe 02, Abschnitt 3.
Eine KI-gestützte Auswertung ist frühestens etwas für eine spätere Version.

## 3b. Ist-Zustand

- Heute läuft die Organisation **auf Papier**, übergangsweise mit **Excel**.
- Folge: Die Exporte sollten sich an den bisherigen Excel-Listen orientieren, damit die Abläufe am Turniertag gleich bleiben.

## 4. Fachliche Regeln

### 4.1 Höhermeldung (DSB) ✅ eingearbeitet
Details, Quellen und Algorithmus: **[01b-hoehermeldung.md](01b-hoehermeldung.md)**. Kurzfassung:
- Schüler und Jugend: keine Höhermeldung.
- Junioren → Herren/Damen. Master → Herren/Damen. Senioren → Master oder Herren/Damen.
- Die leistungsstärkste Klasse ist Herren bzw. Damen der jeweiligen Disziplin.
- Die SpO-Grafik auf S. 22 gilt nur für Schusswaffen. Für Bogen wird der Regeltext von 0.7.1.1 übertragen.
- Die Höhermeldung gehört zum **Schützen**, nicht zur Anmeldung. Sie ist verbindlich für alle Bogenwettbewerbe und gilt beim WSV bis auf Widerruf.
- Das System **ermittelt** die Klasse aus Jahrgang, Geschlecht, Disziplin und Höhermeldung. Eine freie Wahl gibt es nicht.
- Die Ausweichregel der SpO (Klasse nicht ausgeschrieben) wird nicht umgesetzt: Ist die Klasse im Turnier abgewählt, ist keine Anmeldung
  möglich, außer über eine eigene Klasse (3.4).

### 4.2 Fristen
- ✅ Nach dem Meldeschluss sind keine Selbstanmeldungen und kein Storno durch den Melder mehr möglich, nur durch den Sportleiter.
- ✅ Wird der Meldeschluss in die Zukunft verschoben, laufen Erinnerung und Ablehnung zum neuen Termin erneut. Schon abgelehnte
  Anmeldungen bleiben abgelehnt, der Melder kann sich neu anmelden.
- ✅ Ein Turnier mit Anmeldungen kann nicht gelöscht, nur abgesagt werden. Bei abgesagten Turnieren wird nicht mehr abgelehnt.

### 4.3 Löschen nur mit Bestätigung ✅ (2026-12-13)
- Vor jedem Löschen gespeicherter Daten fragt das System nach. Ohne Bestätigung wird nichts gelöscht.
- **Mit zusätzlichem Häkchen** („Ja, ich möchte das endgültig löschen“): Turnier, Verein, Benutzer, Rolle sowie Storno einer Anmeldung durch
  den Sportleiter.
- **Einfache Rückfrage:** Ausschreibung, Klassenvorlage, Vereinslogo, Einladung, eigener Mailtext, Sportleiter-Zuordnung, Schütze aus „Meine
  Schützen“, Storno durch den Melder.
- Ein Verein mit Turnieren und ein Turnier mit Anmeldungen können nicht gelöscht werden.
