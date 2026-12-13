"""Klassentabelle (ersetzt das PDF „WSV-Jahrgangsstufen“): Stichproben gegen docs/WSV-Jahrgangsstufen_2027_v1.pdf."""
from django.test import TestCase


class ClassTableTests(TestCase):
    def table(self, year=2027):
        res = self.client.get(f'/api/masterdata/class-table?sport_year={year}')
        self.assertEqual(res.status_code, 200, res.content)
        return res.json()

    def rows(self, code, year=2027):
        d = next(d for d in self.table(year)['disciplines'] if d['code'] == code)
        return d, {'/'.join(map(str, r['numbers'])): r for r in d['rows']}

    def test_layout_like_pdf(self):
        t = self.table()
        self.assertEqual(t['starts_on'], '2026-10-01')
        self.assertEqual([d['code'] for d in t['disciplines']], ['RB', 'CB', 'BB', 'LB', 'TB'])
        rb, rows = self.rows('RB')
        self.assertEqual(rb['rules']['WA_FREIEN'], '6.10.')
        self.assertEqual(list(rows)[:6], ['24/25', '22/23', '20/21', '30/31', '40/41', '10'])
        self.assertEqual(rows['24/25']['label'], 'Schüler C m+w')
        self.assertEqual(rows['24/25']['birth_years_label'], '2017 und jünger')
        self.assertEqual(rows['14']['birth_years_label'], '1961 und älter')
        _, lb = self.rows('LB')
        self.assertIn('310', lb)  # Herren/Damen nicht zusammengefasst
        self.assertEqual(self.rows('LB')[0]['rules']['WA_FREIEN'], 'RP (6.17.)')

    def test_cells(self):
        _, rows = self.rows('RB')
        cell = rows['22/23']['cells']['WA_FREIEN']
        self.assertEqual(
            (cell['championship'], cell['arrows'], cell['distance_label'], cell['face'], cell['team']),
            ('LM/DM', '2x/1x 36', '25 m', '80 cm', 'gem. M*'),
        )
        self.assertEqual(rows['30/31']['cells']['HALLE']['face_option'], 'wahlweise Vegas-Spot')
        self.assertEqual(rows['11']['cells']['HALLE']['team'], 'b10')
        self.assertEqual(rows['13']['cells']['FELD']['merged_into'], '11')
        feld = rows['10']['cells']['FELD']
        self.assertEqual((feld['championship'], feld['peg'], feld['distance_label']), ('DM', 'rot', '10–60 m'))

    def test_birth_years_follow_sport_year(self):
        _, rows = self.rows('RB', 2028)
        self.assertEqual(rows['24/25']['birth_years_label'], '2018 und jünger')
