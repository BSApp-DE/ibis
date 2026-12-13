"""Eingangsvoraussetzungen (01, 3.3.2): Gebühr, Dokument, finale Bestätigung, Meldeschluss, Erinnerung."""
import datetime
import io
import json
import shutil
import tempfile

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from masterdata.models import Discipline, Federation
from registrations.auth import issue_token
from registrations.models import Registrant, Registration
from registrations.workflow import process_deadline, send_reminders
from tests_base import BaseAPITestCase
from tournaments.models import Tournament

_MEDIA = tempfile.mkdtemp()
_PDF = b'%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF'


def _jpeg_with_exif() -> bytes:
	from PIL import Image
	img = Image.new('RGB', (40, 30), 'white')
	exif = Image.Exif()
	exif[0x010F] = 'Handyhersteller'  # Make
	buf = io.BytesIO()
	img.save(buf, format='JPEG', exif=exif.tobytes())
	return buf.getvalue()


@override_settings(MEDIA_ROOT=_MEDIA)
class RegistrationFlowBase(BaseAPITestCase):
	"""Turnier eines Vereins + Melder; Helfer für Anmeldung und Sportleiter-Aktionen."""

	@classmethod
	def tearDownClass(cls):
		shutil.rmtree(_MEDIA, ignore_errors=True)
		super().tearDownClass()

	def setUp(self):
		super().setUp()
		cache.clear()
		_, _, blatt = self.make_region_tree()
		self.verein = self.make_verein(blatt)
		self.sportleiter = self.make_sportleiter(self.verein)
		self.today = timezone.localdate()
		self.t = Tournament.objects.create(
			verein=self.verein, title='Vereinsmeisterschaft Halle', kind='TURNIER', competition_type='HALLE',
			date_from=self.today + datetime.timedelta(days=14), date_to=self.today + datetime.timedelta(days=14),
			registration_deadline=self.today + datetime.timedelta(days=7), location='Halle',
			status=Tournament.Status.ENTWURF,
		)
		self.melder = Registrant.objects.create(email='melder@test.de')
		self.rb = Discipline.objects.get(code='RB')
		self.archer_no = 100000000000

	# ── Helfer ───────────────────────────────────────────────────────────────

	def rauth(self):
		token, _ = issue_token(self.melder)
		return {'HTTP_AUTHORIZATION': f'Bearer {token}'}

	def configure(self, **data):
		data.setdefault('status', 'VEROEFFENTLICHT')
		return self.patch_json(f'/api/tournaments/{self.t.id}', data, user=self.sportleiter)

	def add_archer(self, age=30):
		self.archer_no += 1
		data = {
			'federation_id': Federation.objects.get(code='WSV').id, 'member_no': str(self.archer_no),
			'last_name': 'Muster', 'first_name': f'Max{self.archer_no}', 'birth_year': self.t.sport_year - age,
			'gender': 'M',
		}
		res = self.client.post('/api/registrant/archers', json.dumps(data), content_type='application/json', **self.rauth())
		self.assertEqual(res.status_code, 201, res.content)
		return res.json()['id']

	def register(self, age=30, **kw):
		data = {'archer_id': self.add_archer(age), 'discipline_id': self.rb.id, 'publication_consent': True, **kw}
		return self.client.post(
			f'/api/registrant/tournaments/{self.t.id}/registrations', json.dumps(data),
			content_type='application/json', **self.rauth(),
		)

	def upload(self, rid, content=_PDF, name='zettel.pdf'):
		return self.client.post(
			f'/api/registrant/registrations/{rid}/document', {'file': SimpleUploadedFile(name, content)}, **self.rauth(),
		)

	def sl(self, rid, action, data=None):
		url = f'/api/tournaments/{self.t.id}/registrations/{rid}/{action}'
		return self.post_json(url, data or {}, user=self.sportleiter)

	def fees(self, adult='12.00', youth='6.00'):
		return [{'class_group': 'ERWACHSENE', 'amount': adult}, {'class_group': 'JUGEND', 'amount': youth}]


class RequirementTests(RegistrationFlowBase):

	def test_without_requirements_confirmed_immediately(self):
		self.configure()
		res = self.register()
		self.assertEqual(res.status_code, 201, res.content)
		body = res.json()
		self.assertIsNotNone(body['confirmed_at'])
		self.assertEqual(body['reference'], 'A-0001')
		self.assertEqual(self.register().json()['reference'], 'A-0002')
		self.assertIn('bestätigt', mail.outbox[0].subject)

	def test_publish_needs_complete_fee_table(self):
		res = self.configure(fee_enabled=True, affiliations=['Verein', 'Extern'],
			fees=[{'class_group': 'ERWACHSENE', 'affiliation': 'Verein', 'amount': '10'}])
		self.assertEqual(res.status_code, 400)
		self.assertIn('Jugend / Verein', res.json()['detail'])
		self.t.refresh_from_db()
		self.assertEqual(self.t.status, 'ENTWURF')  # nichts gespeichert (Transaktion)

	def test_fee_with_affiliation(self):
		res = self.configure(fee_enabled=True, affiliations=['Verein', 'Extern'], fees=[
			{'class_group': g, 'affiliation': a, 'amount': amt}
			for g, a, amt in [('ERWACHSENE', 'Verein', '10'), ('ERWACHSENE', 'Extern', '15'),
				('JUGEND', 'Verein', '5'), ('JUGEND', 'Extern', '8')]
		])
		self.assertEqual(res.status_code, 200, res.content)
		pub = self.client.get(f'/api/public/tournaments/{self.t.id}').json()
		extern = next(a['id'] for a in pub['affiliations'] if a['name'] == 'Extern')
		self.assertEqual(self.register().status_code, 400)  # Zugehörigkeit fehlt
		body = self.register(affiliation_id=extern).json()
		self.assertEqual(body['fee_amount'], '15.00')
		self.assertEqual(body['open_items'], ['ZAHLUNG_OFFEN'])
		self.assertIn('A-0001', body['payment_purpose'])
		self.assertIn(body['payment_purpose'], mail.outbox[-1].body)
		youth = self.register(age=16, affiliation_id=extern).json()  # Jugend
		self.assertEqual(youth['fee_amount'], '8.00')

	def test_document_and_payment_any_order_then_final_confirmation(self):
		self.configure(requires_document=True, fee_enabled=True, fees=self.fees())
		rid = self.register().json()['id']
		self.assertEqual(self.upload(rid).json()['open_items'], ['DOKUMENT_OFFEN', 'ZAHLUNG_OFFEN'])
		self.assertEqual(self.sl(rid, 'payment/confirm').json()['open_items'], ['DOKUMENT_OFFEN'])
		mail.outbox.clear()
		res = self.sl(rid, 'document/accept').json()
		self.assertEqual(res['open_items'], [])
		self.assertIsNotNone(res['confirmed_at'])
		self.assertEqual(len(mail.outbox), 1)
		self.assertIn('Finale Bestätigung', mail.outbox[0].subject)

	def test_reject_document_and_reupload(self):
		self.configure(requires_document=True)
		rid = self.register().json()['id']
		self.upload(rid)
		mail.outbox.clear()
		res = self.sl(rid, 'document/reject', {'reason': 'Unterschrift fehlt'})
		self.assertEqual(res.json()['document_status'], 'ABGELEHNT')
		self.assertIn('Unterschrift fehlt', mail.outbox[0].body)
		res = self.upload(rid)
		self.assertEqual(res.json()['document_status'], 'OFFEN')
		self.assertEqual(res.json()['document_reject_reason'], '')

	def test_upload_validation_and_exif_removed(self):
		self.configure(requires_document=True)
		rid = self.register().json()['id']
		self.assertEqual(self.upload(rid, b'<html>nope</html>', 'x.pdf').status_code, 400)
		res = self.upload(rid, _jpeg_with_exif(), 'foto.jpg')
		self.assertEqual(res.status_code, 200, res.content)
		r = Registration.objects.get(pk=rid)
		from PIL import Image
		with r.document.open('rb') as fh:
			self.assertEqual(len(Image.open(fh).getexif()), 0)
		res = self.client.get(f'/api/tournaments/{self.t.id}/registrations/{rid}/document', **self.auth(self.sportleiter))
		self.assertEqual(res['Content-Type'], 'image/jpeg')

	def test_document_only_by_own_registrant(self):
		self.configure(requires_document=True)
		rid = self.register().json()['id']
		self.melder = Registrant.objects.create(email='fremd@test.de')
		self.assertEqual(self.upload(rid).status_code, 404)

	def test_fee_on_site_is_no_requirement(self):
		self.configure(fee_enabled=True, fee_on_site=True, fees=self.fees())
		body = self.register().json()
		self.assertIsNotNone(body['confirmed_at'])
		self.assertEqual(body['fee_amount'], '12.00')
		self.assertTrue(body['fee_on_site'])

	def test_deadline_rejects_missing_but_not_unchecked(self):
		self.configure(requires_document=True)
		missing = self.register().json()['id']
		unchecked = self.register().json()['id']
		self.upload(unchecked)
		Tournament.objects.filter(pk=self.t.pk).update(registration_deadline=self.today - datetime.timedelta(days=1))
		self.t.refresh_from_db()
		mail.outbox.clear()
		self.assertEqual(process_deadline(self.t), 1)
		self.assertEqual(Registration.objects.get(pk=missing).status, 'ABGELEHNT')
		self.assertEqual(Registration.objects.get(pk=unchecked).status, 'AKTIV')
		self.assertEqual(len(mail.outbox), 1)
		self.assertEqual(process_deadline(self.t), 0)  # idempotent
		# nach dem Meldeschluss keine Ablehnung mehr, akzeptieren geht weiterhin
		self.assertEqual(self.sl(unchecked, 'document/reject', {'reason': 'zu spät'}).status_code, 400)
		self.assertEqual(self.sl(unchecked, 'document/accept').status_code, 200)

	def test_reminder_to_sportleiter_once(self):
		self.configure(requires_document=True)
		rid = self.register().json()['id']
		self.upload(rid)
		mail.outbox.clear()
		Tournament.objects.filter(pk=self.t.pk).update(registration_deadline=self.today + datetime.timedelta(days=2))
		self.assertEqual(send_reminders(), 1)
		self.assertEqual(mail.outbox[0].to, [self.sportleiter.email])
		self.assertIn('1 ungeprüfter Schießzettel', mail.outbox[0].body)
		self.assertEqual(send_reminders(), 0)

	def test_foreign_sportleiter_cannot_review(self):
		self.configure(requires_document=True)
		rid = self.register().json()['id']
		fremd = self.make_sportleiter(self.make_verein(self.verein.region, name='Fremd', identifier='DWTST002'), 'fremd')
		res = self.post_json(f'/api/tournaments/{self.t.id}/registrations/{rid}/document/accept', {}, user=fremd)
		self.assertEqual(res.status_code, 403)

	def test_zero_fee_needs_no_payment(self):
		# Vereinsmitglieder zahlen nichts: Überweisung entfällt, mit Schießzettel bleibt nur das Dokument offen
		self.configure(fee_enabled=True, affiliations=['Verein', 'Extern'], fees=[
			{'class_group': g, 'affiliation': a, 'amount': amt}
			for g in ('ERWACHSENE', 'JUGEND') for a, amt in (('Verein', '0'), ('Extern', '10.00'))
		])
		aff = {a.name: a.id for a in self.t.affiliations.all()}
		res = self.register(affiliation_id=aff['Verein'])
		self.assertEqual(res.status_code, 201, res.content)
		body = res.json()
		self.assertIsNotNone(body['confirmed_at'])
		self.assertEqual(body['open_items'], [])
		self.assertFalse(body['requires_payment'])
		self.assertEqual(body['payment_purpose'], '')
		ext = self.register(affiliation_id=aff['Extern']).json()
		self.assertIsNone(ext['confirmed_at'])
		self.assertEqual(ext['open_items'], ['ZAHLUNG_OFFEN'])

		self.configure(requires_document=True)
		doc = self.register(affiliation_id=aff['Verein']).json()
		self.assertEqual(doc['open_items'], ['DOKUMENT_FEHLT'])
		self.assertEqual(self.upload(doc['id']).status_code, 200)
		self.assertEqual(self.sl(doc['id'], 'document/accept').status_code, 200)
		r = Registration.objects.get(pk=doc['id'])
		self.assertIsNotNone(r.confirmed_at)
