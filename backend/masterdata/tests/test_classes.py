"""Klassenzuordnung über das Alter im Sportjahr (Referenz: WSV-Jahrgangsstufen 2027, 01a)."""
import datetime

from django.test import TestCase

from masterdata.models import (
    AgeClass,
    CompetitionClass,
    Discipline,
    find_age_class,
    find_competition_class,
    sport_year_for,
)


class SportYearTests(TestCase):
    def test_sport_year_starts_in_october(self):
        self.assertEqual(sport_year_for(datetime.date(2026, 9, 30)), 2026)
        self.assertEqual(sport_year_for(datetime.date(2026, 10, 1)), 2027)
        self.assertEqual(sport_year_for(datetime.date(2026, 11, 15)), 2027)
        self.assertEqual(sport_year_for(datetime.date(2027, 1, 23)), 2027)


class ClassDataTests(TestCase):
    """Stammdaten aus der Data-Migration."""

    def test_counts(self):
        self.assertEqual(Discipline.objects.count(), 5)
        self.assertEqual(AgeClass.objects.count(), 8)
        self.assertEqual(CompetitionClass.objects.count(), 56)
        self.assertEqual(CompetitionClass.objects.valid_in(2026).count(), 47)  # ohne Traditionell

    def test_birth_years_2027_match_wsv_table(self):
        expected = {
            'SCHUELER_C': '2017 und jünger', 'SCHUELER_B': '2015 – 2016', 'SCHUELER_A': '2013 – 2014',
            'JUGEND': '2010 – 2012', 'JUNIOREN': '2007 – 2009', 'HERREN_DAMEN': '1978 – 2006',
            'MASTER': '1962 – 1977', 'SENIOREN': '1961 und älter',
        }  # fmt: skip
        for a in AgeClass.objects.all():
            self.assertEqual(a.birth_years_label(2027), expected[a.code], a.code)

    def test_birth_years_shift_with_sport_year(self):
        jugend = AgeClass.objects.get(code='JUGEND')
        self.assertEqual(jugend.birth_years(2028), (2011, 2013))

    def test_age_class_boundaries(self):
        cases = {2017: 'SCHUELER_C', 2020: 'SCHUELER_C', 2016: 'SCHUELER_B', 2014: 'SCHUELER_A',
                 2012: 'JUGEND', 2010: 'JUGEND', 2009: 'JUNIOREN', 2006: 'HERREN_DAMEN',
                 1978: 'HERREN_DAMEN', 1977: 'MASTER', 1962: 'MASTER', 1961: 'SENIOREN', 1930: 'SENIOREN'}
        for birth_year, code in cases.items():
            self.assertEqual(find_age_class(birth_year, 2027).code, code, birth_year)

    def test_competition_class_numbers(self):
        rb, cb, bb, tb = (Discipline.objects.get(code=c) for c in ('RB', 'CB', 'BB', 'TB'))
        cases = [
            (rb, 1990, 'M', 2027, 10), (rb, 1990, 'W', 2027, 11), (rb, 2016, 'W', 2027, 23),
            (rb, 1960, 'W', 2027, 15), (cb, 2011, 'W', 2027, 130), (cb, 2011, 'M', 2027, 130),
            (cb, 1970, 'W', 2027, 113), (bb, 2015, 'W', 2027, 223), (bb, 2008, 'M', 2027, 240),
            (tb, 1990, 'M', 2027, 410),
        ]  # fmt: skip
        for disc, by, gender, year, number in cases:
            with self.subTest(disc=disc.code, by=by, gender=gender):
                self.assertEqual(find_competition_class(disc, by, gender, year).number, number)

    def test_same_archer_changes_class_with_sport_year(self):
        rb = Discipline.objects.get(code='RB')
        # Jahrgang 2009: 2027 Junior (18), 2030 Herr (21)
        self.assertEqual(find_competition_class(rb, 2009, 'M', 2027).number, 40)
        self.assertEqual(find_competition_class(rb, 2009, 'M', 2030).number, 10)

    def test_no_class(self):
        cb, tb = Discipline.objects.get(code='CB'), Discipline.objects.get(code='TB')
        self.assertIsNone(find_competition_class(cb, 2018, 'M', 2027))  # kein Compound Schüler C
        self.assertIsNone(find_competition_class(tb, 1990, 'M', 2026))  # TB erst ab 2027


class MasterdataApiTests(TestCase):
    def test_classes_public_with_birth_years(self):
        res = self.client.get('/api/masterdata/classes', {'sport_year': 2027})
        self.assertEqual(res.status_code, 200)
        c10 = next(c for c in res.json() if c['number'] == 10)
        self.assertEqual(c10['name'], 'Recurve Herren')
        self.assertEqual((c10['birth_year_from'], c10['birth_year_to']), (1978, 2006))
        self.assertEqual(len(res.json()), 56)
        self.assertEqual(len(self.client.get('/api/masterdata/classes', {'sport_year': 2026}).json()), 47)

    def test_sport_year(self):
        res = self.client.get('/api/masterdata/sport-year', {'date': '2026-11-15'})
        self.assertEqual(res.json(), {'sport_year': 2027, 'starts_on': '2026-10-01', 'ends_on': '2027-09-30'})

    def test_invalid_sport_year(self):
        self.assertEqual(self.client.get('/api/masterdata/classes', {'sport_year': 5}).status_code, 400)
