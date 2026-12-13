"""Melder-Login, Meine Schützen, Anmeldung mit Klassenermittlung, Storno, Teilnehmerliste."""
import datetime
import re

from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from masterdata.models import Discipline, Federation, determine_class
from registrations.auth import issue_token
from registrations.models import Archer, MagicLinkToken, Registrant, Registration
from tests_base import BaseAPITestCase
from tournaments.models import Tournament


class RegistrationApiTests(BaseAPITestCase):
	def setUp(self):
		super().setUp()
		cache.clear()
		_, _, blatt = self.make_region_tree()
		self.verein = self.make_verein(blatt)
		self.sportleiter = self.make_sportleiter(self.verein)
		today = timezone.localdate()
		self.tournament = Tournament.objects.create(
			verein=self.verein, title='Kreismeisterschaft', kind='TURNIER', competition_type='HALLE',
			date_from=today + datetime.timedelta(days=14), date_to=today + datetime.timedelta(days=14),
			registration_deadline=today + datetime.timedelta(days=7), location='Halle',
			status=Tournament.Status.VEROEFFENTLICHT, allow_multiple_starts=False, forwarding_enabled=True,
		)
		self.wsv = Federation.objects.get(code='WSV')
		self.rb = Discipline.objects.get(code='RB')
		self.cb = Discipline.objects.get(code='CB')
		self.melder = Registrant.objects.create(email='melder@test.de')

	def rauth(self, registrant=None):
		token, _ = issue_token(registrant or self.melder)
		return {'HTTP_AUTHORIZATION': f'Bearer {token}'}

	def rpost(self, url, data, registrant=None):
		import json
		return self.client.post(url, data=json.dumps(data), content_type='application/json', **self.rauth(registrant))

	def archer_payload(self, **kw):
		age = self.tournament.sport_year - 30
		data = {
			'federation_id': self.wsv.id, 'member_no': '1234 5678 9012', 'last_name': 'Muster',
			'first_name': 'Max', 'birth_year': age, 'gender': 'M', 'club_name': 'BSV Test',
		}
		data.update(kw)
		return data

	def add_archer(self, registrant=None, **kw):
		res = self.rpost('/api/registrant/archers', self.archer_payload(**kw), registrant)
		self.assertEqual(res.status_code, 201, res.content)
		return res.json()

	def register(self, archer_id, discipline=None, registrant=None, **kw):
		data = {'archer_id': archer_id, 'discipline_id': (discipline or self.rb).id, 'publication_consent': True}
		data.update(kw)
		return self.rpost(f'/api/registrant/tournaments/{self.tournament.id}/registrations', data, registrant)

	# ── Login ────────────────────────────────────────────────────────────────

	def test_magic_link_flow(self):
		res = self.client.post('/api/registrant/login', data='{"email": "Neu@Test.de "}', content_type='application/json')
		self.assertEqual(res.status_code, 200)
		self.assertEqual(len(mail.outbox), 1)
		token = re.search(r'token=([\w-]+)', mail.outbox[0].body).group(1)
		self.assertFalse(MagicLinkToken.objects.filter(token_hash=token).exists())  # nur Hash gespeichert

		res = self.client.post('/api/registrant/verify', data=f'{{"token": "{token}"}}', content_type='application/json')
		self.assertEqual(res.status_code, 200)
		self.assertEqual(res.json()['email'], 'neu@test.de')
		access = res.json()['access']
		res = self.client.get('/api/registrant/me', HTTP_AUTHORIZATION=f'Bearer {access}')
		self.assertEqual(res.json()['email'], 'neu@test.de')

		# Einmalig verwendbar
		res = self.client.post('/api/registrant/verify', data=f'{{"token": "{token}"}}', content_type='application/json')
		self.assertEqual(res.status_code, 400)

	def test_link_contains_target(self):
		self.client.post(
			'/api/registrant/login', data='{"email": "a@test.de", "next": "/turniere/12/anmelden"}',
			content_type='application/json',
		)
		self.assertIn('next=%2Fturniere%2F12%2Fanmelden', mail.outbox[0].body)
		# fremde Ziele werden ersetzt (kein Open Redirect)
		self.client.post(
			'/api/registrant/login', data='{"email": "b@test.de", "next": "https://evil.example"}',
			content_type='application/json',
		)
		self.assertIn('next=%2Fmelder', mail.outbox[1].body)
		self.assertNotIn('evil', mail.outbox[1].body)

	def test_expired_link(self):
		token = MagicLinkToken.issue(self.melder, None)
		MagicLinkToken.objects.update(expires_at=timezone.now() - datetime.timedelta(minutes=1))
		res = self.client.post('/api/registrant/verify', data=f'{{"token": "{token}"}}', content_type='application/json')
		self.assertEqual(res.status_code, 400)

	def test_tokens_are_not_interchangeable(self):
		# Sportleiter-Token gilt nicht für Melder-Endpunkte, Melder-Token nicht für Sportleiter-Endpunkte
		res = self.client.get('/api/registrant/me', **self.auth(self.sportleiter))
		self.assertEqual(res.status_code, 401)
		res = self.client.get('/api/tournaments', **self.rauth())
		self.assertEqual(res.status_code, 401)

	def test_login_rate_limit_per_email(self):
		for _ in range(7):
			self.client.post('/api/registrant/login', data='{"email": "a@test.de"}', content_type='application/json')
		self.assertEqual(len(mail.outbox), 5)

	# ── Schützen ─────────────────────────────────────────────────────────────

	def test_member_no_validation(self):
		res = self.rpost('/api/registrant/archers', self.archer_payload(member_no='12AB'))
		self.assertEqual(res.status_code, 400)

	def test_known_member_no_does_not_leak_data(self):
		self.add_archer()
		other = Registrant.objects.create(email='zwei@test.de')
		data = self.add_archer(registrant=other, last_name='Anders', first_name='Moritz')
		self.assertEqual(data['last_name'], 'Anders')
		self.assertEqual(Archer.objects.count(), 1)
		self.assertEqual(Archer.objects.get().last_name, 'Muster')

	def test_duplicate_contact(self):
		self.add_archer()
		res = self.rpost('/api/registrant/archers', self.archer_payload(member_no='123456789012'))
		self.assertEqual(res.status_code, 409)

	def test_invalid_promotion(self):
		res = self.rpost('/api/registrant/archers', self.archer_payload(promotion_target='MASTER'))
		self.assertEqual(res.status_code, 400)

	# ── Anmeldung ────────────────────────────────────────────────────────────

	def test_register_determines_class(self):
		a = self.add_archer()
		res = self.register(a['id'], forwarding_requested=True)
		self.assertEqual(res.status_code, 201, res.content)
		self.assertEqual(res.json()['competition_class_name'], 'Recurve Herren')
		self.assertTrue(res.json()['forwarding_requested'])
		self.assertEqual(len(mail.outbox), 1)

	def test_promotion_junior_to_herren(self):
		year = timezone.localdate().year
		a = self.add_archer(birth_year=year - 19, promotion_target='HERREN_DAMEN')
		res = self.register(a['id'])
		self.assertEqual(res.status_code, 201, res.content)
		self.assertTrue(res.json()['is_promoted'])
		self.assertEqual(res.json()['competition_class_name'], 'Recurve Herren')

	def test_promotion_obsolete(self):
		r = determine_class(self.rb, 2000, 'M', 2027, 'HERREN_DAMEN')  # 27 Jahre = Herren
		self.assertFalse(r.is_promoted)
		self.assertTrue(r.promotion_obsolete)

	def test_promotion_removed_on_registration(self):
		a = self.add_archer()
		Archer.objects.update(promotion_target='HERREN_DAMEN')  # z. B. als Junior gesetzt, jetzt Herr
		res = self.register(a['id'])
		self.assertFalse(res.json()['is_promoted'])
		self.assertEqual(Archer.objects.get().promotion_target, '')

	def test_possible_duplicate(self):
		a1 = self.add_archer()
		a2 = self.add_archer(member_no='999988887777')
		self.register(a1['id'])
		self.register(a2['id'])
		res = self.client.get(f'/api/tournaments/{self.tournament.id}/registrations', **self.auth(self.sportleiter))
		self.assertTrue(all(p['possible_duplicate'] for p in res.json()))

	def test_duplicate_and_single_start(self):
		a = self.add_archer()
		self.assertEqual(self.register(a['id']).status_code, 201)
		self.assertEqual(self.register(a['id']).status_code, 409)
		self.assertEqual(self.register(a['id'], discipline=self.cb).status_code, 400)
		self.tournament.allow_multiple_starts = True
		self.tournament.save()
		self.assertEqual(self.register(a['id'], discipline=self.cb).status_code, 201)

	def test_consent_and_deadline(self):
		a = self.add_archer()
		self.assertEqual(self.register(a['id'], publication_consent=False).status_code, 400)
		# Meldeschluss-Tag zählt noch ganz mit
		self.tournament.registration_deadline = timezone.localdate()
		self.tournament.save()
		self.assertEqual(self.register(a['id']).status_code, 201)
		self.tournament.registration_deadline = timezone.localdate() - datetime.timedelta(days=1)
		self.tournament.save()
		res = self.register(a['id'], discipline=self.cb)
		self.assertEqual(res.status_code, 400)
		self.assertIn('Meldeschluss', res.json()['detail'])

	def test_unpublished_tournament(self):
		self.tournament.status = Tournament.Status.ENTWURF
		self.tournament.save()
		a = self.add_archer()
		self.assertEqual(self.register(a['id']).status_code, 404)
		self.assertEqual(self.client.get('/api/public/tournaments').json(), [])

	def test_foreign_archer(self):
		a = self.add_archer()
		other = Registrant.objects.create(email='zwei@test.de')
		self.assertEqual(self.register(a['id'], registrant=other).status_code, 404)

	def test_cancel(self):
		a = self.add_archer()
		reg = self.register(a['id']).json()
		res = self.client.post(f'/api/registrant/registrations/{reg["id"]}/cancel', **self.rauth())
		self.assertEqual(res.json()['status'], 'STORNIERT')
		# Nach Storno erneut anmelden möglich
		self.assertEqual(self.register(a['id']).status_code, 201)
		res = self.client.get('/api/registrant/registrations', **self.rauth())
		self.assertEqual(len(res.json()), 2)

	def test_class_preview(self):
		a = self.add_archer()
		res = self.client.get(
			f'/api/registrant/tournaments/{self.tournament.id}/class-preview?archer_id={a["id"]}', **self.rauth(),
		)
		self.assertEqual(res.status_code, 200)
		self.assertEqual(len(res.json()), Discipline.objects.count())

	# ── Sportleiter ──────────────────────────────────────────────────────────

	def test_participant_list_with_mismatch(self):
		self.add_archer()
		other = Registrant.objects.create(email='zwei@test.de')
		a2 = self.add_archer(registrant=other, last_name='Anders')
		self.register(a2['id'], registrant=other)
		res = self.client.get(f'/api/tournaments/{self.tournament.id}/registrations', **self.auth(self.sportleiter))
		self.assertEqual(res.status_code, 200)
		self.assertEqual(len(res.json()), 1)
		self.assertTrue(res.json()[0]['data_mismatch'])
		self.assertEqual(res.json()[0]['registrant_email'], 'zwei@test.de')

	def test_participant_list_sorted_by_distance_and_face(self):
		# Halle: Schüler A (18 m, 60 cm), Herren RB (18 m, Spots), Schüler C (15 m, 80 cm), Senioren RB (18 m, 40 cm)
		year = self.tournament.sport_year
		people = [
			('Herr', year - 30, '111111111111'),
			('Schueler', year - 13, '222222222222'),
			('Klein', year - 9, '333333333333'),
			('Senior', year - 70, '444444444444'),
		]
		for name, birth, no in people:
			a = self.add_archer(last_name=name, birth_year=birth, member_no=no)
			self.assertEqual(self.register(a['id']).status_code, 201)
		res = self.client.get(f'/api/tournaments/{self.tournament.id}/registrations', **self.auth(self.sportleiter))
		rows = res.json()
		self.assertEqual([r['last_name'] for r in rows], ['Klein', 'Schueler', 'Senior', 'Herr'])
		self.assertEqual([(r['distance_label'], r['face']) for r in rows],
			[('15 m', '80 cm'), ('18 m', '60 cm'), ('18 m', '40 cm'), ('18 m', 'Spots')])

	def test_participant_list_foreign_verein(self):
		fremd = self.make_verein(self.verein.region, name='Fremd', identifier='DWTST002')
		other = self.make_sportleiter(fremd, username='fremd')
		res = self.client.get(f'/api/tournaments/{self.tournament.id}/registrations', **self.auth(other))
		self.assertEqual(res.status_code, 403)
