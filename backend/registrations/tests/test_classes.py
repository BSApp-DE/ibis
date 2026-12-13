"""Wettkampfklassen je Turnier (01, 3.2.1): WSV-Klassen abwählen, eigene Klassen (Wahlklassen), Vorlagen je Verein."""
from masterdata.models import determine_class
from tournaments.models import ClassTemplate

from .test_requirements import RegistrationFlowBase


class ClassSelectionTests(RegistrationFlowBase):
	def setUp(self):
		super().setUp()
		# 30-jähriger Recurve-Schütze männlich → Recurve Herren
		self.cc = determine_class(self.rb, self.t.sport_year - 30, 'M', self.t.sport_year).competition_class

	def custom(self, **kw):
		data = {
			'name': '40er Vollscheibe', 'base_class_ids': [self.cc.id], 'distance_label': '18 m',
			'face': '40 cm', 'forwarding_allowed': False,
		}
		data.update(kw)
		return data

	def preview(self, archer_id):
		res = self.get(f'/api/registrant/tournaments/{self.t.id}/class-preview?archer_id={archer_id}', **self.rauth())
		self.assertEqual(res.status_code, 200, res.content)
		return next(p for p in res.json() if p['discipline_id'] == self.rb.id)

	def get(self, url, user=None, **headers):
		if user is not None:
			return super().get(url, user=user)
		return self.client.get(url, **headers)

	def test_all_classes_allowed_by_default(self):
		res = self.configure()
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['excluded_class_ids'], [])
		self.assertEqual(res.json()['custom_classes'], [])
		options = self.preview(self.add_archer())['options']
		self.assertEqual([o['custom_class_id'] for o in options], [None])
		self.assertEqual(self.register().status_code, 201)

	def test_excluded_class_blocks_registration(self):
		self.assertEqual(self.configure(excluded_class_ids=[self.cc.id]).status_code, 200)
		self.assertEqual(self.preview(self.add_archer())['options'], [])
		res = self.register()
		self.assertEqual(res.status_code, 400)
		self.assertIn('nicht ausgeschrieben', res.json()['detail'])

	def test_custom_class_is_optional_choice(self):
		self.configure(forwarding_enabled=True, custom_classes=[self.custom()])
		archer = self.add_archer()
		options = self.preview(archer)['options']
		self.assertEqual(len(options), 2)
		custom = options[1]
		self.assertEqual(custom['label'], '40er Vollscheibe')
		self.assertEqual(custom['setup_label'], '18 m · 40 cm')
		self.assertFalse(custom['forwarding_allowed'])

		# ohne Auswahl: WSV-Klasse
		self.assertIsNone(self.register().json()['custom_class_name'])
		# eigene Klasse: Weitermeldung wird bei „ohne Weitermeldung“ nicht übernommen
		res = self.register(custom_class_id=custom['custom_class_id'], forwarding_requested=True)
		self.assertEqual(res.status_code, 201, res.content)
		self.assertEqual(res.json()['custom_class_name'], '40er Vollscheibe')
		self.assertFalse(res.json()['forwarding_requested'])

		rows = self.get(f'/api/tournaments/{self.t.id}/registrations', user=self.sportleiter).json()
		row = next(r for r in rows if r['custom_class_name'])
		self.assertEqual((row['distance_label'], row['face']), ('18 m', '40 cm'))

	def test_excluded_base_class_only_custom(self):
		self.configure(excluded_class_ids=[self.cc.id], custom_classes=[self.custom()])
		res = self.register()
		self.assertEqual(res.status_code, 400)
		self.assertIn('angebotenen', res.json()['detail'])
		cid = self.t.custom_classes.get().id
		self.assertEqual(self.register(custom_class_id=cid).status_code, 201)

	def test_foreign_custom_class_rejected(self):
		self.configure(custom_classes=[self.custom(base_class_ids=[self.cc.id + 1])])
		cid = self.t.custom_classes.get().id
		self.assertEqual(self.register(custom_class_id=cid).status_code, 400)

	def test_templates_per_verein(self):
		self.configure(custom_classes=[self.custom()])
		url = f'/api/tournaments/class-templates?verein_id={self.verein.id}'
		res = self.get(url, user=self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual([t['name'] for t in res.json()], ['40er Vollscheibe'])
		self.assertEqual(res.json()[0]['base_class_ids'], [self.cc.id])

		# Änderung im Turnier aktualisiert die Vorlage
		cc = self.t.custom_classes.get()
		self.configure(custom_classes=[self.custom(id=cc.id, face='60 cm')])
		self.assertEqual(ClassTemplate.objects.get(verein=self.verein).face, '60 cm')

		_, _, blatt = self.make_region_tree()
		other = self.make_verein(blatt, name='SV Anders', identifier='DWTST002')
		fremd = self.make_sportleiter(other, username='fremd')
		self.assertEqual(self.get(url, user=fremd).status_code, 403)
		tpl = ClassTemplate.objects.get(verein=self.verein)
		self.assertEqual(self.delete(f'/api/tournaments/class-templates/{tpl.id}', user=fremd).status_code, 403)
		self.assertEqual(self.delete(f'/api/tournaments/class-templates/{tpl.id}', user=self.sportleiter).status_code, 204)

	def test_custom_class_with_registrations_cannot_be_removed(self):
		self.configure(custom_classes=[self.custom()])
		cc = self.t.custom_classes.get()
		self.assertEqual(self.register(custom_class_id=cc.id).status_code, 201)
		res = self.configure(custom_classes=[])
		self.assertEqual(res.status_code, 400)
		self.assertTrue(self.t.custom_classes.exists())
		# Umbenennen bleibt möglich, die Anmeldung hängt weiter an der Klasse
		res = self.configure(custom_classes=[self.custom(id=cc.id, name='Vollscheibe 40')])
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['custom_classes'][0]['registration_count'], 1)

	def test_validation(self):
		self.assertEqual(self.configure(custom_classes=[self.custom(base_class_ids=[999999])]).status_code, 400)
		self.assertEqual(self.configure(custom_classes=[self.custom(), self.custom()]).status_code, 400)
		self.assertEqual(self.configure(excluded_class_ids=[999999]).status_code, 400)
