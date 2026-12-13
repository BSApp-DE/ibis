"""Anpassbare Mailtexte: Standard → Verein → Turnier, Platzhalter, Maskierung, Rechte, Vorschau."""
import json

from django.core import mail

from .test_requirements import RegistrationFlowBase


class MailTextTests(RegistrationFlowBase):
	def put(self, url, data, user):
		return self.client.put(url, json.dumps(data), content_type='application/json', **self.auth(user))

	def vurl(self, kind=''):
		return f'/api/vereine/{self.verein.id}/mail-texts' + (f'/{kind}' if kind else '')

	def turl(self, kind=''):
		return f'/api/tournaments/{self.t.id}/mail-texts' + (f'/{kind}' if kind else '')

	def last_mail(self):
		m = mail.outbox[-1]
		return m.subject, m.alternatives[0][0]

	def test_default_then_verein_then_tournament(self):
		self.configure()
		self.register()
		subject, html = self.last_mail()
		self.assertEqual(subject, 'Anmeldung bestätigt: Vereinsmeisterschaft Halle')
		self.assertIn('<strong>bestätigt</strong>', html)

		res = self.put(self.vurl('EINGANG_BESTAETIGT'), {
			'subject': 'Danke, {vorname}! ({anmeldenummer})', 'intro': 'Hallo {vorname} {nachname},\n\nwillkommen beim {ausrichter}.',
			'outro': 'Viele Grüße\n**Sportleitung**',
		}, self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['source'], 'VEREIN')
		self.register()
		subject, html = self.last_mail()
		self.assertTrue(subject.startswith('Danke, Max'))
		self.assertIn('(A-0002)', subject)
		self.assertIn('willkommen beim SV Test', html)
		self.assertIn('Viele Grüße<br><strong>Sportleitung</strong>', html)
		self.assertIn('A-0002', html)  # Anmeldedaten bleiben automatisch drin

		res = self.put(self.turl('EINGANG_BESTAETIGT'), {'subject': 'Turniertext {turnier}', 'intro': 'Nur hier.'}, self.sportleiter)
		self.assertEqual(res.json()['source'], 'TURNIER')
		self.assertEqual(res.json()['inherited']['subject'], 'Danke, {vorname}! ({anmeldenummer})')
		self.register()
		self.assertEqual(self.last_mail()[0], 'Turniertext Vereinsmeisterschaft Halle')

		res = self.delete(self.turl('EINGANG_BESTAETIGT'), user=self.sportleiter)
		self.assertEqual(res.json()['source'], 'VEREIN')
		res = self.delete(self.vurl('EINGANG_BESTAETIGT'), user=self.sportleiter)
		self.assertEqual(res.json()['source'], 'STANDARD')

	def test_html_escaped_and_placeholders_checked(self):
		self.configure()
		res = self.put(self.vurl('EINGANG_BESTAETIGT'), {'subject': 'x', 'intro': '<script>alert(1)</script> {{ r.id }}'}, self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		self.register()
		html = self.last_mail()[1]
		self.assertNotIn('<script>', html)
		self.assertIn('&lt;script&gt;', html)
		res = self.put(self.vurl('BESTAETIGT'), {'subject': 'Hallo {name}', 'intro': ''}, self.sportleiter)
		self.assertEqual(res.status_code, 400)
		self.assertIn('{name}', res.json()['detail'])
		self.assertEqual(self.put(self.vurl('UNBEKANNT'), {'subject': 'x'}, self.sportleiter).status_code, 404)

	def test_list_and_preview(self):
		res = self.get(self.vurl(), user=self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		body = res.json()
		self.assertEqual(len(body['texts']), 6)
		self.assertIn('vorname', [p['key'] for p in body['placeholders']])
		res = self.post_json(self.vurl('EINGANG_VORLAEUFIG') + '/preview', {
			'subject': 'Vorschau {vorname}', 'intro': 'Hallo {vorname}', 'outro': '',
		}, user=self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['subject'], 'Vorschau Max')
		self.assertIn('Gebühr überweisen', res.json()['html'])
		res = self.post_json(self.turl('ABGELEHNT') + '/preview', {'subject': 'x', 'intro': 'y'}, user=self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		self.assertIn('Vereinsmeisterschaft Halle', res.json()['html'])
		self.assertEqual(mail.outbox, [])  # Vorschau verschickt nichts

	def test_foreign_sportleiter_forbidden(self):
		_, _, blatt = self.make_region_tree()
		other = self.make_verein(blatt, name='SV Anders', identifier='DWTST002')
		fremd = self.make_sportleiter(other, username='fremd')
		self.assertEqual(self.get(self.vurl(), user=fremd).status_code, 403)
		self.assertEqual(self.put(self.vurl('BESTAETIGT'), {'subject': 'x'}, fremd).status_code, 403)
		self.assertEqual(self.get(self.turl(), user=fremd).status_code, 403)
