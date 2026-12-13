# Sonstiges

## Projektrahmen ❓

- Auftraggeber / Nutzerkreis:
- Zeitrahmen / erstes Turnier, bei dem das System genutzt werden soll:
- Budget / Betriebskosten:
- Bisheriges Werkzeug: ✅ Papier, übergangsweise Excel. ❓ Beispiel-Excel als Vorlage für die Exporte in `docs/` ablegen

## Glossar

| Begriff | Bedeutung |
|---|---|
| Passe | Serie von Pfeilen, die am Stück geschossen und dann ausgewertet wird (meist 3 oder 6) |
| Auflage | Zielscheibe aus Papier, in verschiedenen Größen (z. B. 40 cm, 80 cm, 122 cm, 3er-Spot) |
| Scheibe / Startposition | Platz an der Schießlinie, z. B. „Scheibe 5 B“ |
| X | Innerer Zehner, zählt 10, dient oft zur Auflösung von Gleichständen |
| M | Fehlschuss (Miss) |
| Wettkampf | Art des Turniers: Halle, WA im Freien, Feldbogen, 3D |
| Disziplin | Bogenart: Recurve (RB), Compound (CB), Blankbogen (BB), Langbogen (LB), Traditioneller Bogen (TB) |
| Sportjahr | Läuft vom 1.10. bis 30.9.; Sportjahr 2027 = 1.10.2026–30.9.2027. Maßgeblich für die Altersklasse |
| Wettkampfklasse | Kombination aus Disziplin, Altersklasse und ggf. Geschlecht, mit Klassennummer (z. B. 10 = RB Herren) |
| Höhermeldung | Dauerhafte Meldung in eine leistungsstärkere Klasse (SpO 0.7.1.1), im Schützenausweis vermerkt, gilt für alle Bogenwettbewerbe |
| Ausweichregel | SpO: Ist die eigene Klasse nicht ausgeschrieben, darf in der nächsthöheren gestartet werden. Im System nicht umgesetzt: abgewählte Klasse = keine Anmeldung (01, 3.4) |
| Schützenausweis | Wettkampfpass des Landesverbands (WSV: 8-stellige Ausweisnummer); enthält ggf. die Höhermeldung |
| Mitgliedsnummer | Nummer des Schützen in seinem Landesverband; zusammen mit dem Landesverband der Personenschlüssel. Pflicht wegen Versicherungsschutz. WSV: nur Ziffern, ca. 12–16 Stellen, nicht identisch mit der Schützenausweisnummer |
| Landesverband | Z. B. WSV (Württemberg), SBSV (Südbaden). Mitgliedsverbände des DSB |
| Ausschreibung | Dokument des Ausrichters mit Datum, Ort, Meldeschluss, Klassen, Startgeld usw. |
| Sportleiter | Vereinsfunktion; legt im System Turniere an und verwaltet sie |
| Ergebniserfasser | Zentraler Anwender, der am Turniertag alle Ergebnisse eingibt |
| Magic Link / Anmeldelink | Einmal gültiger Link per E-Mail, der ohne Passwort einloggt |
| WSV / DSB | Württembergischer Schützenverband / Deutscher Schützenbund |

## Ideen 💡

- Urkundendruck direkt aus dem System
- Automatische Scheibeneinteilung aus der sortierten Teilnehmerliste (bis 30 m: bis zu vier Auflagen je Scheibe, darüber: bis zu vier Schützen je Scheibe)
- QR-Code je Scheibe für die Ergebniserfassung per Smartphone (Ausbaustufe nach zentraler Erfassung)
- KI-gestützte PDF-Auswertung als Ergänzung zur regelbasierten Vorbelegung (Kandidat für Version 2)
- Leinwand-Ansicht mit Live-Rangliste am Turnierplatz
- Ergebnishistorie je Schütze über mehrere Turniere

## Referenzen

- World Archery Rulebook: https://www.worldarchery.sport/rulebook
- DSB-Sportordnung, Stand 01.01.2026: `docs/dsb_sportordnung.pdf`, nur lokal, nicht im Repository (Höhermeldung: Regeltext 0.7.1.1 S. 21; Bogenklassen 6.1.2. Achtung: Die Grafik S. 22 gilt nur für Schusswaffen)
- Höhermeldungs-Formulare: `docs/Hoehermeldung_DSB.pdf`, `docs/Hhermeldung_Wettkampfklasse_Bogen_ab2020.pdf` (WSV)
- WSV-Jahrgangsstufen 2027: `docs/WSV-Jahrgangsstufen_2027_v1.pdf`
- Beispiel-Ausschreibungen: `docs/Beispiele/` (Auswertung in `02-technische-anforderungen.md`, Abschnitt 3.1)
