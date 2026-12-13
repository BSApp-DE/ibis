# Höhermeldung und Klassenwahl (Bogen)

> Stand: 2026-12-03

## Quellen

| Datei | Inhalt |
|---|---|
| `docs/dsb_sportordnung.pdf` | DSB-Sportordnung, Stand 01.01.2026 (nur lokal, nicht im Repository). Relevant: **0.7.1** Wettkampfklassen (Tabelle Bogen, S. 20–21), **0.7.1.1** Wechsel der Wettkampfklasse (Regeltext S. 21), **6.1.2** Wettkampfklassen Bogen (Teil 6, S. 2) |

> ⚠️ Die Grafik „Leistungsstärkere Wettkampfklassen“ (SpO S. 22) verwendet die Klassen Herren/Damen I–V. Sie gilt für
> **Schusswaffen-Disziplinen** und ist für Bogen **nicht** direkt anwendbar. Teil 6 (Bogen) enthält keine eigene Regel zum Klassenwechsel.
> Für Bogen gilt daher der **allgemeine Regeltext von 0.7.1.1**, übertragen auf die Bogenklassen (Abschnitt 2a).
| `docs/Hoehermeldung_DSB.pdf` | DSB-Formular „Erklärung Wechsel der Wettkampfklasse“ (getrennt nach: allgemein / Teil 6 Bogen / Teil 9 Auflage) |
| `docs/Hhermeldung_Wettkampfklasse_Bogen_ab2020.pdf` | WSV-Antrag „Änderung der Wettkampfklasse für alle Bogenwettbewerbe“ |

## 1. Altersklassen Bogen nach SpO 0.7.1 ✅

Maßgeblich ist das Alter, das im Sportjahr erreicht wird („Als Berechnungszeitraum gilt das Sportjahr“).
Diese Tabelle bestätigt die Altersregel in [01a-wettkampfklassen-2027.md](01a-wettkampfklassen-2027.md).

| Klasse | Alter | Nr. m / w (Recurve) |
|---|---|---|
| Schüler C | ≤ 10 | 24 / 25 |
| Schüler B | 11–12 | 22 / 23 |
| Schüler A | 13–14 | 20 / 21 |
| Jugend | 15–17 | 30 / 31 |
| Junioren | 18–20 | 40 / 41 |
| Herren / Damen | 21–49 | 10 / 11 |
| Master | 50–65 | 12 / 13 |
| Senioren | ≥ 66 | 14 / 15 |

Die anderen Disziplinen verwenden dieselben Altersklassen mit eigenem Nummernkreis (CB 1xx, BB 2xx, LB 3xx, TB 4xx).

## 2. Regeln aus SpO 0.7.1.1 und den Formularen

| # | Regel | Quelle |
|---|---|---|
| R1 | **Schüler- und Jugendklassen sind festgeschrieben.** Keine Höhermeldung möglich. | SpO 0.7.1.1, WSV-Antrag |
| R2 | Für **Junioren, Master, Senioren** ist eine Höhermeldung in eine leistungsstärkere Klasse **desselben Geschlechts** möglich. | SpO 0.7.1.1 (Text), WSV-Antrag |
| R3 | Mögliche Ziele bei Bogen: **Herren/Damen** oder **Master m/w**. Daraus folgt: Junioren → Herren/Damen. Master → Herren/Damen. Senioren → Master **oder** Herren/Damen. | WSV-Antrag (Ankreuzfelder), Abstraktion 2a |
| R4 | Die Höhermeldung gilt für **alle Bogenwettkämpfe** (WA im Freien, Halle, Feldbogen, 3D) und alle Disziplinen und ist getrennt von Auflage- und Freihandwettbewerben. | SpO 0.7.1.1, beide Formulare |
| R5 | Sie **bindet** den Schützen: Er muss in **allen** Wettbewerben in der gewählten Klasse starten. Er darf nicht je Turnier wählen. | SpO 0.7.1.1 |
| R6 | Dauer: laut DSB für ein Sportjahr. Laut **WSV bis auf Widerruf**, sie bleibt auch bei einem altersbedingten Klassenwechsel bestehen. Antrag bis 30.09. des Vorjahres. | DSB-Formular / WSV-Antrag |
| R7 | Die Höhermeldung wird beim Verband beantragt und im **Schützenausweis** vermerkt. Der Veranstalter prüft sie nicht selbst. | SpO 0.7.3 Nr. 4, WSV-Antrag |
| R8 | „Die Entscheidung für eine höhere Wettkampfklasse ist dem Veranstalter **bei der Meldung mitzuteilen**. Diese Meldung obliegt bei Einzelwettbewerben dem Schützen.“ | SpO 0.7.1.1 |
| R9 | **Ausweichregel (unabhängig von der Höhermeldung):** Ist die eigene Klasse in einem Wettbewerb **nicht ausgeschrieben**, darf der Schütze in der nächsthöheren Klasse starten. Ist auch diese nicht ausgeschrieben, in der leistungsstärksten: **Herren bzw. Damen der jeweiligen Disziplin**. | SpO 0.7.1.1 (Text), Vorgabe Auftraggeber |
| R10 | Die Ausweichregel gilt **nicht für Schüler** (Klassenbindung). Für **Jugend** gilt sie nur, wenn für Jugend kein Wettbewerb ausgeschrieben ist. | SpO 0.7.1.1 („Schüler- und Jugendklassen sind festgeschrieben“), Ausschreibung Breisgau. ✅ Frage zur Jugend-Ausnahme hinfällig, weil die Ausweichregel im System entfällt (3.3) |
| R11 | Mannschaft: Wer in einer leistungsstärkeren Mannschaft startet, wird im Einzel in seiner tatsächlichen Klasse gewertet. Das ist **für uns nicht relevant**, weil wir keine Mannschaftswertung haben. | SpO 0.7.1.1 |

### 2a. Abstraktion für Bogen ✅

Die **leistungsstärkste Klasse** ist **Herren bzw. Damen** der jeweiligen Disziplin.
Die übrigen Klassen ordnen sich so darunter (Pfeil = „nächsthöhere Klasse“):

```
Schüler C / B / A        festgeschrieben, kein Wechsel
Jugend                   festgeschrieben
Junioren      ─────────►  Herren / Damen
Senioren  ──► Master  ──►  Herren / Damen
```

- Ein Sprung über mehrere Stufen ist erlaubt: Senioren können direkt zu Herren/Damen (WSV-Antrag bietet für alle beide Ziele an).
- ✅ Der Wechsel bleibt im **selben Geschlecht** (Junioren w / Master w / Seniorinnen → Damen) und in derselben Disziplin.
- Bei Disziplinen mit gemeinsamer m/w-Klasse (z. B. CB Jugend 130) gilt die gemeinsame Klassennummer.

## 3. Umsetzung im System 💡

### 3.1 Höhermeldung ist eine Eigenschaft des Schützen, nicht der Anmeldung
- Am Schützen werden gespeichert: `hoehermeldung_klasse` (leer | Herren/Damen | Master) und optional `hoehermeldung_seit_sportjahr`.
- Der Melder gibt sie bei der ersten Anmeldung an („Ich habe eine Höhermeldung im Schützenausweis“). Danach gilt sie für alle weiteren Anmeldungen (R5, R6).
- Das System kann die Angabe nicht prüfen (R7). Der Sportleiter sieht die Höhermeldung in der Teilnehmerliste und im Export,
  die Kontrolle erfolgt vor Ort über den Schützenausweis.
- Plausibilitätsprüfung bei der Eingabe: Eine Höhermeldung ist nur für Junioren, Master und Senioren zulässig (R1, R2). Das Ziel muss höher sein als die Altersklasse.
- ✅ **Wegfall:** Ist das Ziel der Höhermeldung nicht mehr stärker als die eigene Altersklasse (z. B. ein Junior mit Höhermeldung Herren wird 21),
  **entfällt die Höhermeldung automatisch**. Ein Master mit Höhermeldung Herren, der Senior wird, behält sie (WSV: bis auf Widerruf).

### 3.2 Klassenermittlung bei der Anmeldung

Eingaben: Geburtsjahr, Geschlecht, Disziplin, Sportjahr des Turniers, Höhermeldung des Schützen, ggf. angebotene Klassen des Turniers.

```
altersklasse = aus (sportjahr - geburtsjahr)                     # Abschnitt 1
wenn hoehermeldung gesetzt und hoehermeldung > altersklasse:
    klasse = hoehermeldung                                        # R5: verbindlich
sonst:
    klasse = altersklasse
Klassennummer = Tabelle[Sportjahr][Disziplin][klasse][Geschlecht]  # inkl. m/w-gemeinsamer Klassen
```

Ergebnis: Das System **ermittelt genau eine Klasse** je Schütze und Disziplin. Der Melder wählt sie nicht frei.

### 3.3 Angebotene Klassen je Turnier ✅ (geändert 2026-12-13)
- ✅ Alle WSV-Klassen sind vorbelegt; der Sportleiter kann einzelne Klassen **abwählen** und **eigene Klassen** (Wahlklassen) ergänzen
  (01, 3.4).
- ✅ Die **Ausweichregel R9/R10 wird nicht umgesetzt**: Ist die ermittelte Klasse abgewählt, ist keine Anmeldung möglich, außer über eine
  eigene Klasse mit dieser Basisklasse (Entscheidung Auftraggeber).
- Die ermittelte Klasse bleibt genau eine; bei eigenen Klassen wählt der Melder nur zwischen ihr und den Wahlklassen.

## 4. Abgrenzung
- **Klassenzusammenlegung** (WSV-Tabelle „bXXX“, Ausschreibung „mit Compound Herren (110)“) betrifft die **Wertung** gemeinsamer Klassen,
  nicht die Klasse des Schützen. Sie ist unabhängig von der Höhermeldung.
- Turnierspezifische Sonderregeln, z. B. „Blankbogenschützen können auch in Recurve starten“ (Breisgau), deckt R9 nicht ab.
  Sie wären eine Ausnahme pro Turnier ❓.
