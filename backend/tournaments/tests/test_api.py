"""Turnier-API: Scoping, Anlegen/Ändern mit Prüfungen, PDF-Upload, Vorbelegung, Download."""
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart

from tests_base import BaseAPITestCase
from tournaments.models import Tournament

_MEDIA = tempfile.mkdtemp()
EXAMPLE = Path(settings.BASE_DIR).parent / 'docs' / 'Beispiele' / '2027_Kreis_Halle_Ausschreibung.pdf'

# Minimales gültiges PDF mit Textebene (eine Seite, Helvetica)
_TEXT = b'BT /F1 12 Tf 50 770 Td (Kreismeisterschaft Bogen WA Halle 2027) Tj 0 -20 Td (Termin: 13.12.2026) Tj 0 -20 Td (Meldeschluss: 02.12.2026) Tj ET'
_MINI_PDF = (
	b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n'
	b'2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n'
	b'3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R'
	b'/Resources<</Font<</F1 5 0 R>>>>>>endobj\n'
	b'4 0 obj<</Length ' + str(len(_TEXT)).encode() + b'>>stream\n' + _TEXT + b'\nendstream endobj\n'
	b'5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n'
	b'trailer<</Root 1 0 R>>\n%%EOF'
)


def _pdf(name='ausschreibung.pdf', content=_MINI_PDF):
	return SimpleUploadedFile(name, content, content_type='application/pdf')


@override_settings(MEDIA_ROOT=_MEDIA)
class TournamentApiTests(BaseAPITestCase):
	@classmethod
	def tearDownClass(cls):
		shutil.rmtree(_MEDIA, ignore_errors=True)
		super().tearDownClass()

	def setUp(self):
		super().setUp()
		_, _, blatt = self.make_region_tree()
		self.verein = self.make_verein(blatt)
		self.fremd = self.make_verein(blatt, name='Fremd', identifier='DWTST002')
		self.sportleiter = self.make_sportleiter(self.verein)
		self.staff = self.make_staff()

	def test_publish_status_only(self):
		res = self.post_json('/api/tournaments', self.payload(), user=self.sportleiter)
		tid = res.json()['id']
		res = self.patch_json(f'/api/tournaments/{tid}', {'status': 'VEROEFFENTLICHT'}, user=self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['status'], 'VEROEFFENTLICHT')
		res = self.patch_json(f'/api/tournaments/{tid}', {'status': 'ERGEBNISSE_FREIGEGEBEN'}, user=self.sportleiter)
		self.assertEqual(res.status_code, 400)

	def payload(self, **kw):
		data = {
			'verein_id': self.verein.id,
			'title': 'Kreismeisterschaft 2027',
			'kind': 'TURNIER',
			'competition_type': 'HALLE',
			'date_from': '2026-11-29',
			'registration_deadline': '2026-11-23',
			'location': 'Fanny-Leicht-Halle, 70563 Stuttgart',
		}
		data.update(kw)
		return data

	def make_tournament(self, verein=None):
		return Tournament.objects.create(
			verein=verein or self.verein, title='T', competition_type='HALLE',
			date_from='2026-11-29', date_to='2026-11-29',
			registration_deadline='2026-11-23', location='Ort',
		)  # fmt: skip

	def upload(self, url, user, file):
		body = encode_multipart(BOUNDARY, {'pdf': file})
		return self.client.generic('PATCH', url, body, MULTIPART_CONTENT, **self.auth(user))

	# ── Anlegen und Rechte ────────────────────────────────────────────────

	def test_create_sets_defaults(self):
		res = self.post_json('/api/tournaments', self.payload(), self.sportleiter)
		self.assertEqual(res.status_code, 201, res.content)
		body = res.json()
		self.assertEqual(body['date_to'], '2026-11-29')
		self.assertEqual(body['status'], 'ENTWURF')
		self.assertEqual(body['sport_year'], 2027)  # 29.11.2026 liegt im Sportjahr 2027
		self.assertEqual(body['registration_deadline'], '2026-11-23')
		self.assertEqual(Tournament.objects.get().created_by, self.sportleiter)

	def test_create_for_foreign_verein_forbidden(self):
		res = self.post_json('/api/tournaments', self.payload(verein_id=self.fremd.id), self.sportleiter)
		self.assertEqual(res.status_code, 403)

	def test_create_without_permission(self):
		res = self.post_json('/api/tournaments', self.payload(), self.make_user('x'))
		self.assertEqual(res.status_code, 403)

	def test_create_validation(self):
		bad = [
			self.payload(date_to='2026-11-28'),
			self.payload(registration_deadline='2026-12-01'),
			self.payload(value2_enabled=True),
			self.payload(competition_type='XYZ'),
		]
		for data in bad:
			with self.subTest(data):
				res = self.post_json('/api/tournaments', data, self.sportleiter)
				self.assertIn(res.status_code, (400, 422))

	def test_list_is_scoped(self):
		own = self.make_tournament()
		self.make_tournament(self.fremd)
		res = self.get('/api/tournaments', self.sportleiter)
		self.assertEqual([t['id'] for t in res.json()], [own.id])
		self.assertEqual(len(self.get('/api/tournaments', self.staff).json()), 2)

	def test_foreign_tournament_forbidden(self):
		t = self.make_tournament(self.fremd)
		self.assertEqual(self.get(f'/api/tournaments/{t.id}', self.sportleiter).status_code, 403)
		self.assertEqual(self.patch_json(f'/api/tournaments/{t.id}', {'title': 'x'}, self.sportleiter).status_code, 403)
		self.assertEqual(self.delete(f'/api/tournaments/{t.id}', self.sportleiter).status_code, 403)

	# ── Ändern ────────────────────────────────────────────────────────────

	def test_update(self):
		t = self.make_tournament()
		res = self.patch_json(
			f'/api/tournaments/{t.id}',
			{'title': 'Neu', 'date_to': '2026-11-30', 'status': 'VEROEFFENTLICHT'},
			self.sportleiter,
		)
		self.assertEqual(res.status_code, 200, res.content)
		t.refresh_from_db()
		self.assertEqual((t.title, str(t.date_to), t.status), ('Neu', '2026-11-30', 'VEROEFFENTLICHT'))

	def test_sport_year_prefilled_and_editable(self):
		res = self.post_json(
			'/api/tournaments',
			self.payload(date_from='2026-09-20', registration_deadline='2026-09-10'),
			self.sportleiter,
		)
		self.assertEqual(res.json()['sport_year'], 2026)  # berechnet
		res = self.post_json(
			'/api/tournaments',
			self.payload(date_from='2026-09-20', registration_deadline='2026-09-10', sport_year=2027),
			self.sportleiter,
		)
		self.assertEqual(res.json()['sport_year'], 2027)  # folgendes Sportjahr
		t_id = res.json()['id']
		res = self.patch_json(f'/api/tournaments/{t_id}', {'sport_year': 2029}, self.sportleiter)
		self.assertEqual(res.status_code, 400)  # mehr als ein Jahr Abweichung
		res = self.patch_json(f'/api/tournaments/{t_id}', {'sport_year': None}, self.sportleiter)
		self.assertEqual(res.json()['sport_year'], 2026)  # leer = neu berechnen

	def test_update_checks_merged_values(self):
		t = self.make_tournament()
		res = self.patch_json(f'/api/tournaments/{t.id}', {'date_from': '2026-12-01'}, self.sportleiter)
		self.assertEqual(res.status_code, 400)
		res = self.patch_json(f'/api/tournaments/{t.id}', {'status': 'ERGEBNISSE_FREIGEGEBEN'}, self.sportleiter)
		self.assertEqual(res.status_code, 400)

	# ── PDF ───────────────────────────────────────────────────────────────

	def test_extract_rejects_non_pdf(self):
		res = self.client.post(
			'/api/tournaments/extract',
			{'pdf': SimpleUploadedFile('x.pdf', b'<html>', content_type='application/pdf')},
			**self.auth(self.sportleiter),
		)
		self.assertEqual(res.status_code, 400)

	def test_extract_mini_pdf(self):
		res = self.client.post('/api/tournaments/extract', {'pdf': _pdf()}, **self.auth(self.sportleiter))
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['date_from'], '2026-12-13')
		self.assertEqual(res.json()['registration_deadline'], '2026-12-02')
		self.assertFalse(Tournament.objects.exists())

	def test_extract_example(self):
		if not EXAMPLE.exists():
			self.skipTest('Beispiel-PDF fehlt')
		with EXAMPLE.open('rb') as fh:
			res = self.client.post(
				'/api/tournaments/extract',
				{'pdf': SimpleUploadedFile(EXAMPLE.name, fh.read(), content_type='application/pdf')},
				**self.auth(self.sportleiter),
			)
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['location'], 'Fanny-Leicht-Halle, Fanny-Leicht-Str. 33, 70563 Stuttgart-Vaihingen')

	def test_extract_without_permission(self):
		res = self.client.post('/api/tournaments/extract', {'pdf': _pdf()}, **self.auth(self.make_user('x')))
		self.assertEqual(res.status_code, 403)

	def test_upload_download_delete_announcement(self):
		t = self.make_tournament()
		res = self.upload(f'/api/tournaments/{t.id}/announcement', self.sportleiter, _pdf('KM 2027.pdf'))
		self.assertEqual(res.status_code, 200, res.content)
		self.assertTrue(res.json()['has_announcement'])
		self.assertEqual(res.json()['announcement_filename'], 'KM 2027.pdf')
		self.assertEqual(res.json()['extraction']['date_from'], '2026-12-13')
		t.refresh_from_db()
		self.assertNotIn('KM', t.announcement_pdf.name)  # zufälliger Dateiname

		res = self.get(f'/api/tournaments/{t.id}/announcement', self.sportleiter)
		self.assertEqual(res.status_code, 200)
		self.assertEqual(res['Content-Type'], 'application/pdf')
		self.assertTrue(res['Content-Disposition'].startswith('inline'))
		self.assertEqual(b''.join(res.streaming_content)[:5], b'%PDF-')

		path = Path(t.announcement_pdf.path)
		self.assertEqual(self.delete(f'/api/tournaments/{t.id}/announcement', self.sportleiter).status_code, 204)
		self.assertFalse(path.exists())
		self.assertEqual(self.get(f'/api/tournaments/{t.id}/announcement', self.sportleiter).status_code, 404)

	def test_replace_announcement_removes_old_file(self):
		t = self.make_tournament()
		self.upload(f'/api/tournaments/{t.id}/announcement', self.sportleiter, _pdf())
		t.refresh_from_db()
		old = Path(t.announcement_pdf.path)
		self.upload(f'/api/tournaments/{t.id}/announcement', self.sportleiter, _pdf())
		self.assertFalse(old.exists())

	def test_download_foreign_forbidden(self):
		t = self.make_tournament(self.fremd)
		self.upload(f'/api/tournaments/{t.id}/announcement', self.staff, _pdf())
		self.assertEqual(self.get(f'/api/tournaments/{t.id}/announcement', self.sportleiter).status_code, 403)

	def test_pdf_not_served_via_media(self):
		t = self.make_tournament()
		self.upload(f'/api/tournaments/{t.id}/announcement', self.sportleiter, _pdf())
		t.refresh_from_db()
		self.assertEqual(self.client.get(t.announcement_pdf.url).status_code, 404)

	def test_delete_tournament_removes_file(self):
		t = self.make_tournament()
		self.upload(f'/api/tournaments/{t.id}/announcement', self.sportleiter, _pdf())
		t.refresh_from_db()
		path = Path(t.announcement_pdf.path)
		self.assertEqual(self.delete(f'/api/tournaments/{t.id}', self.sportleiter).status_code, 204)
		self.assertFalse(path.exists())
		self.assertFalse(Tournament.objects.exists())
