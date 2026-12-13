"""Ergebnisse: Erfassung, Rangliste (Zusammenlegung, eigene Klassen, Gleichstand, Zeit), Freigabe, Exporte, Öffentlichkeit."""
import datetime
import io
import json

from openpyxl import load_workbook

from masterdata.models import CompetitionClass, Discipline
from registrations.models import Registration
from registrations.tests.test_organizer import OrganizerBase
from results.models import Result
from tournaments.models import Tournament


class ResultBase(OrganizerBase):
	no = 200000000000

	def start(self, last, birth=1990, gender='M', disc='RB', **kw):
		"""Nachmeldung: unabhängig vom Meldeschluss und ohne Voraussetzungen."""
		ResultBase.no += 1
		archer = self.archer(member_no=str(self.no), last_name=last, birth_year=birth, gender=gender)
		res = self.enter(archer=archer, discipline_id=Discipline.objects.get(code=disc).id, **kw)
		self.assertEqual(res.status_code, 201, res.content)
		return res.json()['id']

	@property
	def url(self):
		return f'/api/tournaments/{self.t.id}/results'

	def put(self, rows, user=None):
		data = {'results': [dict(zip(('registration_id', 'status', 'value_1', 'value_2'), r)) for r in rows]}
		return self.client.put(self.url, json.dumps(data), content_type='application/json', **self.auth(user or self.sportleiter))

	def save(self, *rows):
		res = self.put(rows)
		self.assertEqual(res.status_code, 200, res.content)
		return res.json()

	def release(self, user=None):
		return self.post_json(self.url + '/release', {}, user=user or self.sportleiter)

	def ranking(self, body):
		return {g['title']: [(r['rank'], r['last_name']) for r in g['rows']] for g in body['groups']}


class RankingTests(ResultBase):
	def test_ties_and_status(self):
		self.configure()
		ids = [self.start(n) for n in 'ABCDEF']
		body = self.save((ids[0], 'OK', 500), (ids[1], 'OK', 540), (ids[2], 'OK', 520), (ids[3], 'OK', 520),
			(ids[4], 'DISQUALIFIZIERT', 590), (ids[5], 'NICHT_ANGETRETEN'))
		self.assertEqual(self.ranking(body), {
			'10 Recurve Herren': [(1, 'B'), (2, 'C'), (2, 'D'), (4, 'A'), (None, 'F'), (None, 'E')]})
		self.assertIsNone(Result.objects.get(registration_id=ids[4]).value_1)
		self.assertEqual(body['open_count'], 0)

	def test_zero_is_a_result(self):
		self.configure()
		body = self.save((self.start('A'), 'OK', 0))
		self.assertEqual(self.ranking(body), {'10 Recurve Herren': [(1, 'A')]})

	def test_merged_classes_count_in_target_class(self):
		self.configure()
		y = self.t.sport_year
		junior, herr = self.start('Junior', y - 19, disc='CB'), self.start('Herr', y - 30, disc='CB')
		juniorin, dame = self.start('Juniorin', y - 19, 'W', 'CB'), self.start('Dame', y - 30, 'W', 'CB')
		body = self.save((junior, 'OK', 560), (herr, 'OK', 550), (juniorin, 'OK', 500), (dame, 'OK', 510))
		self.assertEqual(self.ranking(body), {
			'110 Compound Herren': [(1, 'Junior'), (2, 'Herr')], '111 Compound Damen': [(1, 'Dame'), (2, 'Juniorin')]})
		self.assertTrue(body['groups'][0]['rows'][0]['class_label'].startswith('140 '))

	def test_custom_class_per_base_class(self):
		base = [CompetitionClass.objects.get(number=n).id for n in (10, 14)]
		res = self.configure(custom_classes=[{'name': '40er Vollscheibe', 'base_class_ids': base}])
		cid = res.json()['custom_classes'][0]['id']
		y = self.t.sport_year
		a, b = self.start('Herr', y - 30, custom_class_id=cid), self.start('Senior', y - 70, custom_class_id=cid)
		c = self.start('Normal', y - 30)
		self.assertEqual(self.ranking(self.save((a, 'OK', 400), (b, 'OK', 450), (c, 'OK', 300))), {
			'10 Recurve Herren': [(1, 'Normal')],
			'40er Vollscheibe – 10 Recurve Herren': [(1, 'Herr')],
			'40er Vollscheibe – 14 Recurve Senioren': [(1, 'Senior')]})

	def test_time_and_second_value(self):
		self.configure(value1_type='TIME', value1_label='Zeit', value2_enabled=True, value2_label='Ringe', value2_type='POINTS')
		a, b, c, d = (self.start(n) for n in 'ABCD')
		body = self.save((a, 'OK', 300, 50), (b, 'OK', 300, 60), (c, 'OK', 250, None), (d, 'OK', 300, None))
		self.assertEqual(self.ranking(body)['10 Recurve Herren'], [(1, 'C'), (2, 'B'), (3, 'A'), (4, 'D')])


class EntryRuleTests(ResultBase):
	def test_rejects_and_saves_nothing(self):
		self.configure()
		a, b = self.start('A'), self.start('B')
		self.assertEqual(self.put([(a, 'OK', 500), (b, 'OK', None)]).status_code, 400)
		self.assertFalse(Result.objects.exists())
		self.assertEqual(self.put([(a, 'GEWONNEN', 5)]).status_code, 400)
		self.assertEqual(self.put([(a, 'OK', 5), (a, 'OK', 6)]).status_code, 400)
		self.assertEqual(self.put([(a, 'OK', -1)]).status_code, 422)
		self.assertEqual(self.put([(999999, 'OK', 5)]).status_code, 400)
		self.sl(b, 'cancel')
		self.assertEqual(self.put([(b, 'OK', 5)]).status_code, 400)

	def test_clear_and_partial_save(self):
		self.configure()
		a, b = self.start('A'), self.start('B')
		self.save((a, 'OK', 500), (b, 'OK', 400))
		body = self.save((a, '', None))
		self.assertEqual(body['open_count'], 1)
		self.assertEqual(Result.objects.get().registration_id, b)
		self.assertEqual(Result.objects.get().entered_by, self.sportleiter)

	def test_rights_status_and_liga(self):
		self.assertEqual(self.put([(1, 'OK', 5)]).status_code, 400)  # Entwurf
		self.configure()
		a = self.start('A')
		self.assertEqual(self.put([(a, 'OK', 5)], user=self.fremd).status_code, 403)
		self.assertEqual(self.get(self.url, user=self.fremd).status_code, 403)
		self.assertEqual(self.client.get(self.url).status_code, 401)
		self.assertEqual(self.release(self.fremd).status_code, 403)
		self.configure(kind='LIGA')
		self.assertEqual(self.get(self.url, user=self.sportleiter).status_code, 400)

	def test_value_types_locked_once_entered(self):
		self.configure()
		a = self.start('A')
		self.save((a, 'OK', 5))
		for change in ({'value1_type': 'TIME'}, {'value2_enabled': True, 'value2_label': 'x', 'value2_type': 'TIME'}, {'kind': 'LIGA'}):
			self.assertEqual(self.configure(**change).status_code, 400, change)
		# Maske schickt immer alle Felder: unveränderte Werte sind erlaubt
		self.assertEqual(self.configure(title='Neu', value1_type='POINTS', value2_enabled=False, value2_type=None).status_code, 200)


class ReleaseTests(ResultBase):
	def prepare(self):
		self.configure(forwarding_enabled=True)
		self.a = self.start('A', forwarding_requested=True)
		self.b = self.start('B', forwarding_requested=True)
		self.c = self.start('C')

	def public(self):
		return self.client.get(f'/api/public/results/{self.t.id}')

	def test_release_cycle(self):
		self.prepare()
		self.save((self.a, 'OK', 500), (self.b, 'NICHT_ANGETRETEN'))
		self.assertIn('Meldeschluss', self.release().json()['detail'])
		self.close()
		self.assertIn('fehlen noch 1', self.release().json()['detail'])
		self.save((self.c, 'OK', 510))
		self.assertEqual(self.public().status_code, 404)
		self.assertEqual(self.get(f'/api/tournaments/{self.t.id}/export/forwarding', user=self.sportleiter).status_code, 400)
		res = self.release()
		self.assertEqual(res.status_code, 200, res.content)
		self.assertFalse(res.json()['editable'])
		# gesperrt: Ergebnisse, Storno, Status
		self.assertEqual(self.put([(self.a, 'OK', 1)]).status_code, 400)
		self.assertEqual(self.sl(self.a, 'cancel').status_code, 400)
		self.assertEqual(self.configure(status='ENTWURF').status_code, 400)
		self.assertEqual(self.release().status_code, 400)
		self.assertEqual(self.post_json(self.url + '/withdraw', {}, user=self.sportleiter).status_code, 200)
		self.assertEqual(self.public().status_code, 404)
		self.save((self.a, 'OK', 520))

	def test_public_fields_and_list(self):
		self.prepare()
		self.close()
		self.save((self.a, 'OK', 500), (self.b, 'OK', 480), (self.c, 'OK', 510))
		self.release()
		res = self.public()
		self.assertEqual(res.status_code, 200)
		self.assertEqual(self.ranking(res.json())['10 Recurve Herren'], [(1, 'C'), (2, 'A'), (3, 'B')])
		self.assertEqual(set(res.json()['groups'][0]['rows'][0]), {
			'rank', 'last_name', 'first_name', 'club_name', 'class_label', 'status', 'value_1', 'value_2'})
		self.assertNotIn(str(self.no), res.content.decode())
		self.assertEqual(len(self.client.get('/api/public/results').json()), 1)
		self.assertTrue(self.client.get('/api/public/tournaments').json()[0]['has_results'])
		Tournament.objects.update(is_public=False)
		self.assertEqual(self.client.get('/api/public/results').json(), [])
		self.assertEqual(self.public().status_code, 200)

	def test_rejected_at_deadline_needs_no_result(self):
		self.configure(requires_document=True)
		self.register()
		a = self.start('A')
		self.close()
		body = self.save((a, 'OK', 5))
		self.assertEqual(len(body['rows']), 1)
		self.assertEqual(Registration.objects.filter(status='ABGELEHNT').count(), 1)
		self.assertEqual(self.release().status_code, 200)


class ResultExportTests(ResultBase):
	def rows(self, kind):
		res = self.get(f'/api/tournaments/{self.t.id}/export/{kind}', user=self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content[:200])
		head, *rows = load_workbook(io.BytesIO(res.content)).active.iter_rows(values_only=True)
		return [dict(zip(head, r)) for r in rows]

	def test_exports(self):
		self.configure(forwarding_enabled=True, value1_label='Klasse', value2_enabled=True, value2_label='Laufzeit', value2_type='TIME')
		a = self.start('A', forwarding_requested=True)
		b = self.start('B', forwarding_requested=True)
		c = self.start('C')
		self.close()
		self.save((a, 'OK', 500, 605), (b, 'DISQUALIFIZIERT'))
		rows = {r['Nachname']: r for r in self.rows('results')}
		self.assertEqual((rows['A']['Platz'], rows['A']['Klasse (2)'], rows['A']['Klasse']), (1, 500, 'Recurve Herren'))
		self.assertEqual(rows['A']['Laufzeit'], datetime.timedelta(seconds=605))
		self.assertEqual((rows['B']['Platz'], rows['B']['Ergebnisstatus']), (None, 'Disqualifiziert'))
		self.assertEqual(rows['C']['Ergebnisstatus'], 'offen')
		self.save((c, 'OK', 510, 600))
		self.release()
		rows = self.rows('forwarding')
		self.assertEqual([(r['Nachname'], r['Platz']) for r in rows], [('A', 2)])
		self.assertNotIn('E-Mail Melder', rows[0])
		self.assertEqual(self.get(f'/api/tournaments/{self.t.id}/export/results', user=self.fremd).status_code, 403)
