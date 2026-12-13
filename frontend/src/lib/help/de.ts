import type { HelpTexts } from './types';

export const de: HelpTexts = {
	public: {
		title: 'Hilfe: Anmeldung und Registrierung',
		intro:
			'Hier steht Schritt für Schritt, wie du Schützen zu einem Turnier anmeldest und wie du deinen Verein registrierst.',
		sections: [
			{
				id: 'konto',
				icon: 'signpost-split',
				title: 'Brauche ich ein Konto?',
				points: [
					'**Ich möchte an einem Turnier teilnehmen oder Schützen anmelden:** Nein. Du brauchst nur eine E-Mail-Adresse. Weiter bei „Schützen anmelden“.',
					'**Ich möchte mit meinem Verein Turniere ausrichten:** Ja. Dafür registrierst du deinen Verein. Weiter bei „Verein registrieren“.'
				]
			},
			{
				id: 'anmelden',
				icon: 'person-plus',
				title: 'Schützen anmelden',
				intro:
					'So meldest du dich selbst oder andere an, zum Beispiel deine Kinder oder Vereinsmitglieder.',
				steps: [
					'Öffne **Turniere** im Menü und klicke beim gewünschten Turnier auf **Anmelden**. Hast du einen Link oder QR-Code vom Ausrichter bekommen, kommst du damit direkt dorthin.',
					'Beim ersten Mal wirst du nach deiner E-Mail-Adresse gefragt. Gib sie ein und klicke auf **Anmeldelink anfordern**.',
					'Öffne die E-Mail und klicke auf den Link. Du landest wieder beim Turnier und bist angemeldet. Ein Passwort gibt es nicht.',
					'Lege den Schützen an: Landesverband, Mitgliedsnummer, Name, Jahrgang, Geschlecht und Verein. Beim nächsten Turnier wählst du ihn nur noch aus der Liste aus.',
					'Wähle die **Disziplin**, zum Beispiel Recurve. Die Wettkampfklasse ermittelt das System aus Jahrgang und Geschlecht.',
					'Setze das Häkchen zur Veröffentlichung und klicke auf **Verbindlich anmelden**. Du bekommst eine Bestätigung per E-Mail.'
				],
				note: 'Die Mitgliedsnummer steht auf dem Schützenausweis. Sie ist Pflicht, weil der Schütze sonst nicht versichert ist.',
				links: [{ label: 'Zu den Turnieren', href: '/turniere' }]
			},
			{
				id: 'voraussetzungen',
				icon: 'clipboard-check',
				title: 'Vorläufig oder bestätigt?',
				intro:
					'Manche Turniere verlangen einen Schießzettel oder eine Gebühr. Dann ist die Anmeldung zunächst **vorläufig**.',
				points: [
					'**Schießzettel:** Lade ihn bei der Anmeldung oder später unter **Meine Anmeldungen** hoch. Möglich sind ein Foto (JPG, PNG, WebP) oder ein PDF mit höchstens 10 MB. Bitte keine anderen persönlichen Dokumente hochladen.',
					'**Gebühr:** Überweise den Betrag mit dem Verwendungszweck aus der E-Mail. Die Bankverbindung steht in der Ausschreibung. Manche Turniere kassieren stattdessen vor Ort.',
					'**Finale Bestätigung:** Sobald der Ausrichter alles geprüft hat, bekommst du eine E-Mail. Erst dann ist der Startplatz fest.'
				],
				note: 'Achte auf den Meldeschluss: Fehlt dann noch etwas, wird die Anmeldung abgelehnt.'
			},
			{
				id: 'meine-anmeldungen',
				icon: 'list-check',
				title: 'Meine Anmeldungen ansehen oder stornieren',
				steps: [
					'Öffne **Meine Anmeldungen**. Bist du nicht mehr angemeldet, forderst du mit derselben E-Mail-Adresse einen neuen Link an.',
					'In der Liste siehst du zu jeder Anmeldung den Stand und was noch fehlt.',
					'Zum Stornieren klickst du auf das rote Kreuz und bestätigst. Das geht bis zum Meldeschluss, danach nur noch über den Ausrichter.',
					'Nach dem Turnier kommst du von hier aus zu den Ergebnissen.'
				],
				links: [{ label: 'Meine Anmeldungen', href: '/melder' }]
			},
			{
				id: 'verein',
				icon: 'building-add',
				title: 'Verein registrieren',
				intro:
					'Für Vereine, die Turniere ausrichten möchten. Wer registriert, wird automatisch **Sportleiter** des Vereins.',
				only: 'registration',
				steps: [
					'Klicke oben rechts auf **Registrieren**.',
					'Wähle einen Benutzernamen (Kleinbuchstaben, keine Leerzeichen), gib deine E-Mail-Adresse an und vergib ein Passwort mit mindestens 8 Zeichen.',
					'Trage den Vereinsnamen ein, wähle die Region und gib die Vereinsnummer deines Landesverbands ein.',
					'Klicke auf **Registrieren**. Eine kurze Sicherheitsprüfung läuft von selbst.',
					'Melde dich mit Benutzername und Passwort an. Danach bekommst du einen 6-stelligen Code per E-Mail, den du ebenfalls eingibst.'
				],
				note: 'Gibt es deinen Verein schon in Ibis? Dann registriere ihn nicht noch einmal, sondern bitte den dortigen Sportleiter um eine Einladung.',
				links: [{ label: 'Jetzt registrieren', href: '/register' }]
			},
			{
				id: 'einladung',
				icon: 'envelope-open',
				title: 'Ich habe eine Einladung bekommen',
				steps: [
					'Öffne den Link in der E-Mail. Er ist 7 Tage gültig.',
					'Wähle einen Benutzernamen und ein Passwort.',
					'Melde dich an. Du bist dem Verein schon als Sportleiter zugeordnet.'
				]
			},
			{
				id: 'passwort',
				icon: 'key',
				title: 'Passwort vergessen',
				intro:
					'Das betrifft nur Sportleiter und Administratoren. Wer Schützen anmeldet, hat kein Passwort und fordert einfach einen neuen Anmeldelink an.',
				steps: [
					'Klicke auf der Seite **Anmelden** auf **Passwort vergessen?**.',
					'Gib deinen Benutzernamen oder deine E-Mail-Adresse ein und klicke auf **Link anfordern**.',
					'Öffne die E-Mail und klicke auf den Link. Dort steht auch dein Benutzername.',
					'Gib das neue Passwort zweimal ein und klicke auf **Passwort speichern**.',
					'Melde dich neu an. Den 6-stelligen Code brauchst du wie gewohnt zusätzlich.'
				],
				note: 'Der Link ist eine Stunde gültig und funktioniert nur einmal. Auf allen anderen Geräten wirst du abgemeldet.',
				links: [{ label: 'Passwort vergessen', href: '/passwort-vergessen' }]
			},
			{
				id: 'fragen',
				icon: 'question-circle',
				title: 'Häufige Fragen',
				faq: [
					{
						q: 'Die E-Mail mit dem Anmeldelink kommt nicht an.',
						a: 'Schau im Spam-Ordner nach und prüfe, ob die Adresse richtig geschrieben war. Fordere dann einen neuen Link an. Nach mehreren Versuchen kurz hintereinander musst du bis zu einer Stunde warten.'
					},
					{
						q: 'Der Link ist ungültig.',
						a: 'Der Link gilt 30 Minuten und nur einmal. Fordere einfach einen neuen an.'
					},
					{
						q: 'Kann ich mehrere Schützen anmelden?',
						a: 'Ja. Lege jeden Schützen einmal an und melde sie nacheinander an. Alle erscheinen unter „Meine Anmeldungen“.'
					},
					{
						q: 'Ich finde das Turnier nicht in der Liste.',
						a: 'Manche Turniere sind nicht öffentlich, zum Beispiel Vereinsmeisterschaften. Sie sind nur über den Link oder QR-Code des Ausrichters erreichbar.'
					},
					{
						q: 'Die angezeigte Klasse passt nicht.',
						a: 'Prüfe Jahrgang, Geschlecht und Höhermeldung des Schützen unter „Meine Schützen“. Es zählt das Alter im Sportjahr, nicht das Alter am Turniertag. Das Sportjahr beginnt am 1. Oktober.'
					},
					{
						q: 'Ich habe die falsche Disziplin gewählt.',
						a: 'Storniere die Anmeldung und melde den Schützen neu an. Das geht bis zum Meldeschluss.'
					},
					{
						q: 'Wer sieht meine Daten?',
						a: 'Öffentlich sind in Ergebnislisten nur Name, Verein, Klasse, Ergebnis und Platz. Mitgliedsnummer, Jahrgang und E-Mail-Adresse sieht nur der Ausrichter.'
					},
					{
						q: 'Der 6-stellige Code für Sportleiter kommt nicht an.',
						a: 'Schau im Spam-Ordner nach und klicke dann auf „Code erneut senden“. Es gilt immer nur der neueste Code, und zwar 5 Minuten lang. Nach drei falschen Eingaben musst du dich neu anmelden.'
					},
					{
						q: 'Ich bin Sportleiter und habe keinen Zugriff mehr auf meine E-Mail-Adresse.',
						a: 'Wende dich an den Administrator. Ohne E-Mail kannst du weder ein neues Passwort noch den Code zur Anmeldung empfangen.'
					}
				]
			}
		]
	},
	management: {
		title: 'Hilfe: Turniere und Verwaltung',
		intro:
			'Diese Seite begleitet dich vom Anlegen eines Turniers bis zur Ergebnisliste und erklärt die Verwaltung deines Vereins.',
		sections: [
			{
				id: 'ablauf',
				icon: 'map',
				title: 'Der Ablauf im Überblick',
				steps: [
					'Turnier anlegen und die Ausschreibung hochladen',
					'Turnier veröffentlichen und den Anmeldelink verteilen',
					'Anmeldungen prüfen: Schießzettel und Zahlungen',
					'Nach dem Meldeschluss die Teilnehmerliste als Excel-Datei laden',
					'Ergebnisse erfassen und freigeben'
				],
				links: [{ label: 'Zu meinen Turnieren', href: '/verwaltung/turniere' }]
			},
			{
				id: 'anlegen',
				icon: 'trophy',
				title: 'Turnier anlegen',
				steps: [
					'Öffne **Verwaltung** → **Turniere** und klicke auf **Neues Turnier**.',
					'Ziehe die Ausschreibung als PDF in das Feld links. Termin, Ort und Meldeschluss werden daraus vorbelegt.',
					'Vergleiche die markierten Felder mit dem PDF und korrigiere sie, wenn nötig. Die automatische Erkennung kann sich irren.',
					'Klicke auf **Turnier anlegen**. Das Turnier ist jetzt ein **Entwurf** und für niemanden sonst sichtbar.'
				],
				note: 'Du kannst ein Turnier auch ohne PDF anlegen und alles von Hand eintragen.'
			},
			{
				id: 'einstellen',
				icon: 'sliders',
				title: 'Klassen, Gebühren und Voraussetzungen einstellen',
				intro:
					'Die Einstellungen sind auf Reiter verteilt. **Speichern** gilt immer für alle Reiter.',
				points: [
					'**Klassen & Wertung:** Alle WSV-Klassen sind zugelassen. Einzelne kannst du abwählen oder eigene Klassen anlegen, zum Beispiel „40er Vollscheibe“. Hier schaltest du auch die Weitermeldung ein.',
					'**Anmeldung:** Hier legst du fest, ob das Turnier öffentlich in der Liste steht, ob ein Schießzettel nötig ist und welche Gebühr gilt. Mit 0 € ist die Anmeldung kostenfrei.',
					'**Mailtexte:** Über die Schaltfläche oben passt du die automatischen E-Mails an die Melder an.'
				]
			},
			{
				id: 'veroeffentlichen',
				icon: 'megaphone',
				title: 'Veröffentlichen und einladen',
				steps: [
					'Öffne im Turnier die **Übersicht**. Die Checkliste zeigt, ob noch etwas fehlt.',
					'Klicke auf **Veröffentlichen**. Ab jetzt können sich Schützen bis zum Meldeschluss anmelden.',
					'Kopiere den Anmeldelink oder lade den QR-Code herunter, zum Beispiel für eine E-Mail, die Vereinsseite oder einen Aushang.'
				],
				note: 'Muss ein Turnier ausfallen, klicke auf **Turnier absagen**. Die Melder werden dabei nicht automatisch benachrichtigt.'
			},
			{
				id: 'anmeldungen',
				icon: 'clipboard-check',
				title: 'Anmeldungen prüfen',
				intro: 'Öffne im Turnier oben rechts **Teilnehmer**.',
				points: [
					'**Nur zu prüfen** zeigt die Anmeldungen, bei denen du etwas tun musst.',
					'**Schießzettel:** Öffne ihn, vergleiche die Angaben und wähle **Akzeptieren** oder **Ablehnen**. Bei einer Ablehnung bekommt der Melder deine Begründung per E-Mail.',
					'**Zahlung:** Ist das Geld auf dem Konto, klicke auf **Zahlung bestätigen**. Suche dazu nach der Anmeldenummer aus dem Verwendungszweck, zum Beispiel A-0042.',
					'**Nachmelden:** Trage Schützen selbst ein, auch nach dem Meldeschluss. Die Anmeldung ist sofort bestätigt.',
					'**Stornieren:** Klicke auf das rote Kreuz neben der Anmeldenummer und bestätige.',
					'**Gelbe Hinweise** („doppelt?“ oder ein Warndreieck) bedeuten: Bitte Name, Jahrgang oder Mitgliedsnummer prüfen.'
				],
				note: 'Prüfe Schießzettel vor dem Meldeschluss. Danach kannst du sie nicht mehr ablehnen. Anmeldungen ohne Schießzettel oder ohne bestätigte Zahlung werden zum Meldeschluss automatisch abgelehnt.'
			},
			{
				id: 'excel',
				icon: 'file-earmark-excel',
				title: 'Teilnehmerliste in Excel verwenden',
				steps: [
					'Öffne im Turnier **Teilnehmer** und klicke auf **Excel-Export**.',
					'Öffne die heruntergeladene Datei in Excel oder einem ähnlichen Programm.',
					'Für die Scheibeneinteilung nutzt du die Spalten **Scheibe** und **Position** (A bis D). **Auflage gemeinsam** zeigt, ob alle Schützen einer Scheibe auf dieselbe Auflage schießen.',
					'Zum Aushängen löschst du vorher Spalten mit persönlichen Daten: Mitgliedsnummer, Jahrgang, Gebühr und E-Mail.'
				],
				note: 'Lade die Liste für den Turniertag erst, wenn alle Meldungen feststehen. Mit jeder neuen Anmeldung oder jedem Storno verschieben sich die Scheibennummern. Änderungen in der Excel-Datei wirken sich nicht auf Ibis aus.'
			},
			{
				id: 'ergebnisse',
				icon: '123',
				title: 'Ergebnisse erfassen und freigeben',
				steps: [
					'Öffne im Turnier oben rechts **Ergebnisse**.',
					'Trage die Ringzahlen ein. Die Eingabetaste springt zum nächsten Schützen.',
					'Wer nicht da war, bekommt den Status **nicht angetreten**. Alle offenen kannst du mit einem Klick darauf setzen.',
					'Klicke auf **Speichern** und prüfe den Reiter **Rangliste**.',
					'Klicke auf **Ergebnisse freigeben**. Die Liste ist dann öffentlich und gesperrt.'
				],
				points: [
					'**Ergebnisliste (Excel)** lädt alle Ergebnisse mit Platz.',
					'**Weitermeldeliste (Excel)** enthält alle Schützen, die weitergemeldet werden möchten und gewertet sind. Es gibt sie erst nach der Freigabe.',
					'**Fehler entdeckt?** Nimm die Freigabe zurück, korrigiere das Ergebnis und gib es erneut frei.'
				],
				note: 'Die Freigabe ist erst nach dem Meldeschluss möglich und nur, wenn kein Ergebnis mehr offen ist. Bei Ligen werden keine Ergebnisse erfasst.'
			},
			{
				id: 'verein',
				icon: 'building',
				title: 'Verein und weitere Sportleiter',
				intro: 'Öffne **Verwaltung** → **Vereine**.',
				points: [
					'**Vereinsdaten und Logo:** Webseite, Kontakt-E-Mail, Beschreibung und Logo pflegst du selbst. Name, Vereinsnummer und Region ändert der Administrator.',
					'**Sportleiter einladen:** Gib die E-Mail-Adresse ein und klicke auf **Einladung senden**. Der Link gilt 7 Tage. Wer schon ein Konto hat, wird sofort zugeordnet.',
					'**Mailtexte:** Hier angepasste Texte gelten für alle Turniere des Vereins.'
				],
				links: [{ label: 'Zu den Vereinen', href: '/verwaltung/vereine' }]
			},
			{
				id: 'profil',
				icon: 'person-gear',
				title: 'Eigenes Konto',
				intro: 'Klicke oben rechts auf deinen Benutzernamen und dann auf **Profil**.',
				points: [
					'E-Mail-Adresse und Passwort ändern. Hast du das Passwort vergessen, hilft **Passwort vergessen?** auf der Anmeldeseite.',
					'Statt des Codes per E-Mail eine Authenticator-App nutzen: Klicke auf **TOTP einrichten** und scanne den QR-Code mit der App.'
				],
				links: [{ label: 'Zum Profil', href: '/profile' }]
			},
			{
				id: 'benutzer',
				icon: 'shield-lock',
				title: 'Benutzer und Rollen (Administrator)',
				only: 'admin',
				intro: 'Öffne **Verwaltung** → **Benutzerverwaltung**.',
				points: [
					'**Benutzer anlegen** und ihm Rollen geben. Ein Sportleiter braucht die Rolle **Sportleiter** und muss zusätzlich auf der Vereinsseite seinem Verein zugeordnet sein.',
					'**Zugang sperren:** Schalte **Aktiv** aus, statt das Konto zu löschen.',
					'**Authenticator-App verloren:** Klicke beim Benutzer auf **TOTP zurücksetzen**. Danach bekommt er den Code wieder per E-Mail.',
					'**Vereine** anlegen und löschen kann nur der Administrator. Ein Verein mit Turnieren lässt sich nicht löschen.'
				]
			},
			{
				id: 'fragen',
				icon: 'question-circle',
				title: 'Häufige Fragen',
				faq: [
					{
						q: 'Warum kann ich das Turnier nicht löschen?',
						a: 'Es gibt schon Anmeldungen. Sage das Turnier stattdessen ab. So bleiben die Daten erhalten.'
					},
					{
						q: 'Warum ist „Veröffentlichen“ grau?',
						a: 'In der Checkliste der Übersicht steht, was fehlt, zum Beispiel ein Betrag in der Gebührentabelle. Ein Klick auf den Eintrag führt zur richtigen Stelle.'
					},
					{
						q: 'Kann ich den Meldeschluss verlängern?',
						a: 'Ja, unter „Grunddaten“. Bereits abgelehnte Anmeldungen bleiben abgelehnt. Diese Schützen können sich neu anmelden.'
					},
					{
						q: 'Was passiert mit ungespeicherten Änderungen?',
						a: 'Unten erscheint „Ungespeicherte Änderungen“. Verlässt du die Seite, fragt Ibis nach. Nur das Hochladen und Entfernen der Ausschreibung wirkt sofort.'
					},
					{
						q: 'Wie lege ich ein ähnliches Turnier noch einmal an?',
						a: 'Lege ein neues Turnier an. Eigene Klassen übernimmst du dabei über „Aus Vorlage“, sie werden je Verein gemerkt.'
					}
				]
			}
		]
	}
};
