"""Öffentliche Turniere (Liste/Kalender auf der Startseite) und nicht öffentliche (nur über den Link)."""
import datetime

from .test_requirements import RegistrationFlowBase


class PublicTournamentTests(RegistrationFlowBase):
	def ids(self, query=''):
		res = self.client.get(f'/api/public/tournaments{query}')
		self.assertEqual(res.status_code, 200, res.content)
		return [t['id'] for t in res.json()]

	def test_public_flag(self):
		self.configure()
		self.assertTrue(self.t.__class__.objects.get(pk=self.t.pk).is_public)
		self.assertEqual(self.ids(), [self.t.id])
		res = self.configure(is_public=False)
		self.assertEqual(res.status_code, 200, res.content)
		self.assertFalse(res.json()['is_public'])
		self.assertEqual(self.ids(), [])
		# über den Link weiter erreichbar und anmeldbar
		self.assertEqual(self.client.get(f'/api/public/tournaments/{self.t.id}').status_code, 200)
		self.assertEqual(self.register().status_code, 201)

	def test_calendar_range(self):
		self.configure()
		d = self.t.date_from
		month = f'?date_from={d.replace(day=1)}&date_to={d.replace(day=1) + datetime.timedelta(days=40)}'
		self.assertEqual(self.ids(month), [self.t.id])
		before = f'?date_from={d - datetime.timedelta(days=60)}&date_to={d - datetime.timedelta(days=30)}'
		self.assertEqual(self.ids(before), [])
		self.assertEqual(self.client.get('/api/public/tournaments?date_from=2027-01-01').status_code, 400)
		self.assertEqual(
			self.client.get('/api/public/tournaments?date_from=2027-01-01&date_to=2029-01-01').status_code, 400
		)
