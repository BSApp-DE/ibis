from datetime import date, time
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.test import SimpleTestCase

from tournaments.extraction import extract_from_pdf, extract_from_text, find_dates, issue_date

EXAMPLES = Path(settings.BASE_DIR).parent / 'docs' / 'Beispiele'

# Erwartete Werte = Testbasis aus docs/projekt/02-technische-anforderungen.md, Abschnitt 3.1
# (Titel, Turnierart, Wettkampf, Termin von, Termin bis, weitere Termine, Meldeschluss, Uhrzeit, Ort)
EXPECTED = {
	'2027_LM-Halle_Ausschreibung_v2.pdf': (
		'Württembergische Meisterschaften 2027 -WA Bogen in der Halle', 'TURNIER', 'HALLE',
		date(2027, 1, 23), date(2027, 1, 24), [], date(2026, 12, 13), None,
		'WeilerSportZentrum – In der Röte – 71093 Weil im Schönbuch',
	),
	'dyuf4ytgt8hk2yhk8nunyn2losxka5um.pdf': (
		'Kreismeisterschaft Bogen WA Halle 2027', 'TURNIER', 'HALLE',
		date(2026, 12, 13), date(2026, 12, 13), [], date(2026, 12, 2), None,
		'Sporthalle II, Schwarzwaldstraße 12A, 79379 Müllheim',
	),
	'nbdspd0utpnj7jpozruiaqkwdbccnlnw.pdf': (
		'Kreismeisterschaft WA Bogen in der Halle Sportjahr 2027', 'TURNIER', 'HALLE',
		date(2026, 12, 6), date(2026, 12, 6), [], date(2026, 11, 22), time(18, 0),
		'Alte Turnhalle, Öhringer Str.. 74632 Neuenstein',
	),
	'2027_Kreis_Halle_Ausschreibung.pdf': (
		'Kreismeisterschaft 2027', 'TURNIER', 'HALLE',
		date(2026, 11, 29), date(2026, 11, 29), [], date(2026, 11, 23), None,
		'Fanny-Leicht-Halle, Fanny-Leicht-Str. 33, 70563 Stuttgart-Vaihingen',
	),
	'Ausschreibung LLA.pdf': (
		'Landesliga A Sportjahr 2026/2027', 'LIGA', 'HALLE',
		date(2026, 11, 22), date(2027, 2, 21), [date(2027, 2, 21)], date(2026, 10, 27), None,
		'Franz-Baum-Halle, Franz-Baumweg, 73642 Welzheim',
	),
	'Ausschreibung LLC.pdf': (
		'Landesliga C Sportjahr 2026/2027', 'LIGA', 'HALLE',
		date(2026, 11, 21), date(2027, 2, 20), [date(2027, 2, 20)], date(2026, 10, 27), None,
		'Franz-Baum-Halle, Franz-Baumweg, 73642 Welzheim',
	),
	'Ausschreibung Landesligen Stuttgart im Freien.pdf': (
		'Landesligen Stuttgart im Freien', 'LIGA', 'WA_FREIEN',
		date(2026, 7, 18), date(2026, 7, 19), [], date(2026, 6, 1), None,
		'Bogenplatz des BSC Schömberg, Kapfenhardter Str. 53, 75328 Schömberg-Langenbrand',
	),
	'Ausschreibung-Vereinsmeisterschaften-Halle-2027.pdf': (
		'Vereinsmeisterschaft Bogen Halle Sportjahr 2027', 'VEREINSMEISTERSCHAFT', 'HALLE',
		date(2026, 10, 4), date(2026, 11, 20), [], date(2026, 11, 20), None,
		'Sporthalle Anne-Frank-Gemeinschaftsschule, Hechingerstr. 73, Stuttgart-Möhringen',
	),
	'Ausschreibung-Vereinsmeisterschaften2026 imFreien.pdf': (
		'Vereinsmeisterschaft Bogen im Freien 2026', 'VEREINSMEISTERSCHAFT', 'WA_FREIEN',
		date(2026, 4, 19), date(2026, 5, 11), [], date(2026, 5, 11), None,
		'Logauweg 21, Stuttgart-Fasanenhof',
	),
	'Ausschreibung_Nacht_der_langen_Pfeile.pdf': (
		'Nacht der langen Pfeile', 'TURNIER', None,
		date(2027, 3, 5), date(2027, 3, 6), [], date(2027, 2, 14), None,
		'Bogenhalle der SGi Welzheim, Welzheim, Franz-Baum-Weg',
	),
}  # fmt: skip


def _has_pdfplumber():
	try:
		import pdfplumber  # noqa: F401
	except ImportError:
		return False
	return True


@skipUnless(EXAMPLES.is_dir() and _has_pdfplumber(), 'Beispiel-PDFs oder pdfplumber fehlen')
class ExampleAnnouncementTests(SimpleTestCase):
	"""Regressionstest gegen die echten Ausschreibungen in docs/Beispiele/."""

	def test_examples(self):
		for name, exp in EXPECTED.items():
			path = EXAMPLES / name
			if not path.exists():
				continue
			with self.subTest(name):
				r = extract_from_pdf(path)
				got = (
					r.title, r.kind, r.competition_type, r.date_from, r.date_to, r.additional_dates,
					r.registration_deadline, r.registration_deadline_time, r.location,
				)  # fmt: skip
				self.assertEqual(got, exp)


class DateParsingTests(SimpleTestCase):
	def one(self, text):
		hits = find_dates(text)
		self.assertEqual(len(hits), 1, text)
		return hits[0].date_from, hits[0].date_to

	def test_formats(self):
		d = date(2026, 11, 15)
		self.assertEqual(self.one('15.11.2026'), (d, d))
		self.assertEqual(self.one('15.11.26'), (d, d))
		self.assertEqual(self.one('Sa., 15. November 2026'), (d, d))
		self.assertEqual(self.one('15.November 2026'), (d, d))
		self.assertEqual(self.one('am 15. Nov. 2026'), (d, d))

	def test_ranges(self):
		self.assertEqual(self.one('am 23.-24. Januar 2027 im'), (date(2027, 1, 23), date(2027, 1, 24)))
		self.assertEqual(self.one('15.–16.11.2026'), (date(2026, 11, 15), date(2026, 11, 16)))
		self.assertEqual(self.one('30.11.–01.12.2026'), (date(2026, 11, 30), date(2026, 12, 1)))
		self.assertEqual(
			self.one('15. und 16. November 2026'), (date(2026, 11, 15), date(2026, 11, 16))
		)

	def test_ignores_rule_numbers(self):
		self.assertEqual(find_dates('Recurve 6.20.30 18 m, SpO 0.10.10, Sp0 0.9.4.1'), [])

	def test_missing_year_uses_context(self):
		hits = find_dates('am 15. November', context_year=2026)
		self.assertEqual(hits[0].date_from, date(2026, 11, 15))

	def test_issue_date(self):
		self.assertEqual(issue_date('Stuttgart, den 29. September 2026'), date(2026, 9, 29))
		self.assertEqual(issue_date('Seite 1 von 8 Bad Krozingen, 08.11.2026'), date(2026, 11, 8))
		self.assertEqual(issue_date('Stuttgart – Fasanenhof, den 04.10.26'), date(2026, 10, 4))
		self.assertIsNone(issue_date('Termin Sonntag, 29.11.2026'))
		self.assertIsNone(issue_date('Meldeschluss: Mo, 23.11.2026'))


class TextRuleTests(SimpleTestCase):
	def test_numbered_keywords_without_colon(self):
		r = extract_from_text(
			'Kreismeisterschaft Bogen Halle 2027\n'
			'Stuttgart, 07.11.2026\n'
			'1. Termin Sonntag, 29.11.2026 (1 Durchgang)\n'
			'2. Ort: Fanny-Leicht-Halle\nFanny-Leicht-Str. 33\n70563 Stuttgart-Vaihingen\n'
			'3. Wettbewerb: WA Runde\n'
			'8. Meldeschluss: Mo, 23.11.2026\n'
		)
		self.assertEqual(r.date_from, date(2026, 11, 29))
		self.assertEqual(r.registration_deadline, date(2026, 11, 23))
		self.assertEqual(r.location, 'Fanny-Leicht-Halle, Fanny-Leicht-Str. 33, 70563 Stuttgart-Vaihingen')

	def test_ignores_vorschiesstermin_and_parentheses(self):
		r = extract_from_text(
			'Kreismeisterschaft Halle 2027\n'
			'Vorschießtermin: 01.12.2026\n'
			'Termin: 13.12.2026 (Schüler evtl. 12.12.2026)\n'
			'Meldeschluss: 02.12.2026\n'
		)
		self.assertEqual((r.date_from, r.date_to), (date(2026, 12, 13), date(2026, 12, 13)))

	def test_range_over_line_break(self):
		r = extract_from_text(
			'Nacht der langen Pfeile – ein Turnier\n'
			'Termin: Freitag, 05.03.2027, 21:00 Uhr bis Samstag,\n06.03.2027, 09:00 Uhr\n'
			'Anmeldeschluss: 14.02.2027\n'
		)
		self.assertEqual((r.date_from, r.date_to), (date(2027, 3, 5), date(2027, 3, 6)))

	def test_deadline_in_sentence(self):
		r = extract_from_text(
			'Landesliga A Sportjahr 2026/2027 in der Halle\n'
			'1. Wettkampftag: am Sonntag, den 22.11.2026 um 14:00 Uhr\n'
			'Bitte melde Deine Schützen bis spätestens 27. Oktober 2026 über die URL\n'
		)
		self.assertEqual(r.registration_deadline, date(2026, 10, 27))

	def test_kind_and_league_range(self):
		r = extract_from_text(
			'Landesliga A Sportjahr 2026/2027 Recurve Halle\n'
			'1. Wettkampftag: am Sonntag, den 22.11.2026 um 14:00 Uhr\n'
			'2. Wettkampftag: am Sonntag, den 21.02.2027 um 14:00 Uhr\n'
		)
		self.assertEqual(r.kind, 'LIGA')
		self.assertEqual((r.date_from, r.date_to), (date(2026, 11, 22), date(2027, 2, 21)))
		self.assertEqual(r.warnings, [])
		r = extract_from_text('Ausschreibung Vereinsmeisterschaft\nBogen Halle Sportjahr 2027\nTermin: 20.11.2026\n')
		self.assertEqual(r.kind, 'VEREINSMEISTERSCHAFT')

	def test_deadline_after_event_is_dropped(self):
		r = extract_from_text(
			'Vereinsturnier Halle 2027 mit Text\nTermin: 10.01.2027\nMeldeschluss: 20.01.2027\n'
		)
		self.assertIsNone(r.registration_deadline)
		self.assertTrue(r.warnings)

	def test_no_text(self):
		r = extract_from_text('   \n ')
		self.assertFalse(r.has_text)
		self.assertIsNone(r.date_from)

	def test_title_from_filename_ignores_hash(self):
		text = 'Verband e.V.\nsonstiger Text ohne Titel, aber lang genug für die Prüfung.\n'
		self.assertEqual(
			extract_from_text(text, 'Ausschreibung_Nacht_der_langen_Pfeile.pdf').title,
			'Nacht der langen Pfeile',
		)
		self.assertIsNone(extract_from_text(text, 'dyuf4ytgt8hk2yhk8nunyn2losxka5um.pdf').title)
