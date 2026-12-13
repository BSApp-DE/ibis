"""Sportleiter: Excel-Export, Nachmeldung, Storno; Meldeschluss verschieben, Löschsperre, Auslieferung von /media/."""
import datetime
import io
from pathlib import Path

from django.conf import settings
from django.core import mail
from openpyxl import load_workbook

from masterdata.models import CompetitionClass, Discipline, Federation
from registrations.models import Archer, Registrant, Registration
from registrations.workflow import process_deadline
from tournaments.models import Tournament

from .test_requirements import RegistrationFlowBase, _jpeg_with_exif


class OrganizerBase(RegistrationFlowBase):
	def setUp(self):
		super().setUp()
		_, _, blatt = self.make_region_tree()
		self.fremd = self.make_sportleiter(self.make_verein(blatt, 'SV Anders', 'DWTST002'), username='fremd')

	@property
	def base(self):
		return f'/api/tournaments/{self.t.id}/registrations'

	def archer(self, **kw):
		return {
			'federation_id': Federation.objects.get(code='WSV').id, 'member_no': '0012345678901234',
			'last_name': 'Nach', 'first_name': 'Nora', 'birth_year': self.t.sport_year - 30, 'gender': 'W',
			'club_name': 'SV Gast', **kw,
		}

	def enter(self, user=None, archer=None, **kw):
		data = {'archer': archer or self.archer(), 'discipline_id': self.rb.id, 'publication_consent': True, **kw}
		return self.post_json(self.base, data, user=user or self.sportleiter)

	def close(self):
		Tournament.objects.filter(pk=self.t.pk).update(registration_deadline=self.today - datetime.timedelta(days=1))
		self.t.refresh_from_db()


class EntryTests(OrganizerBase):
	def test_after_deadline_confirmed_without_requirements(self):
		self.configure(requires_document=True, fee_enabled=True, fees=self.fees())
		self.close()
		res = self.enter(email='Gast@Test.de')
		self.assertEqual(res.status_code, 201, res.content)
		body = res.json()
		self.assertIsNotNone(body['confirmed_at'])
		self.assertEqual((body['open_items'], body['requires_document'], body['requires_payment']), ([], False, False))
		self.assertEqual(body['fee_amount'], '12.00')
		self.assertEqual(body['member_no'], '0012345678901234')
		self.assertEqual(Registration.objects.get().entered_by, self.sportleiter)
		self.assertEqual(mail.outbox[-1].to, ['gast@test.de'])
		self.assertIn('bestätigt', mail.outbox[-1].subject)
		self.assertNotIn('stornieren', mail.outbox[-1].alternatives[0][0])  # Meldeschluss ist vorbei
		# Meldeschluss-Verarbeitung lässt die Nachmeldung stehen, Zahlung bleibt markierbar
		self.assertEqual(process_deadline(self.t), 0)
		self.assertIsNotNone(self.sl(body['id'], 'payment/confirm').json()['payment_confirmed_at'])
		self.assertIsNotNone(self.sl(body['id'], 'payment/revoke').json()['confirmed_at'])

	def test_without_email_no_mail(self):
		self.configure()
		res = self.enter()
		self.assertEqual(res.status_code, 201, res.content)
		self.assertIsNone(res.json()['registrant_email'])
		self.assertEqual(mail.outbox, [])

	def test_checks(self):
		self.assertEqual(self.enter().status_code, 400)  # Entwurf
		self.configure()
		self.assertEqual(self.enter(publication_consent=False).status_code, 400)
		self.assertEqual(self.enter(archer=self.archer(member_no='12')).status_code, 400)
		self.assertEqual(self.enter(email='keine-mail').status_code, 400)
		self.assertEqual(self.enter(user=self.fremd).status_code, 403)
		self.assertEqual(self.client.post(self.base, '{}', content_type='application/json').status_code, 401)
		self.assertEqual((Archer.objects.count(), Registrant.objects.filter(email='keine-mail').count()), (0, 0))
		self.assertEqual(self.enter().status_code, 201)
		self.assertEqual(self.enter().status_code, 409)  # Dublette

	def test_failed_entry_leaves_no_data(self):
		self.configure(excluded_class_ids=[CompetitionClass.objects.get(number=11).id])
		self.assertEqual(self.enter(email='gast@test.de').status_code, 400)
		self.assertFalse(Archer.objects.exists())
		self.assertFalse(Registrant.objects.filter(email='gast@test.de').exists())

	def test_known_archer_is_neither_shown_nor_changed(self):
		self.configure()
		self.add_archer()
		known = Archer.objects.get()
		res = self.enter(archer=self.archer(member_no=known.member_no))
		self.assertEqual(res.status_code, 201, res.content)
		self.assertTrue(res.json()['data_mismatch'])
		self.assertNotIn(known.first_name, res.content.decode())
		known.refresh_from_db()
		self.assertEqual(known.last_name, 'Muster')

	def test_class_preview(self):
		self.configure()
		url = self.base + '/class-preview'
		res = self.post_json(url, self.archer(), user=self.sportleiter)
		self.assertEqual(res.status_code, 200, res.content)
		rb = next(p for p in res.json() if p['discipline_id'] == self.rb.id)
		self.assertEqual((rb['competition_class_number'], rb['already_registered']), (11, False))
		self.assertFalse(Archer.objects.exists())
		self.enter()
		rb = next(p for p in self.post_json(url, self.archer(), user=self.sportleiter).json() if p['discipline_id'] == self.rb.id)
		self.assertTrue(rb['already_registered'])
		self.assertEqual(self.post_json(url, self.archer(), user=self.fremd).status_code, 403)


class CancelTests(OrganizerBase):
	def test_cancel_after_deadline_informs_registrant(self):
		self.configure()
		rid = self.register().json()['id']
		self.close()
		mail.outbox.clear()
		self.assertEqual(self.post_json(f'{self.base}/{rid}/cancel', {}, user=self.fremd).status_code, 403)
		res = self.sl(rid, 'cancel')
		self.assertEqual(res.status_code, 200, res.content)
		self.assertEqual(res.json()['status'], 'STORNIERT')
		self.assertEqual(mail.outbox[-1].to, ['melder@test.de'])
		self.assertIn('storniert', mail.outbox[-1].subject)
		self.assertEqual(self.sl(rid, 'cancel').status_code, 400)

	def test_cancel_entry_without_email(self):
		self.configure()
		rid = self.enter().json()['id']
		self.assertEqual(self.sl(rid, 'cancel').status_code, 200)
		self.assertEqual(mail.outbox, [])


class ExportTests(OrganizerBase):
	def export(self, user=None):
		return self.get(f'/api/tournaments/{self.t.id}/export/participants', user=user or self.sportleiter)

	def rows(self):
		res = self.export()
		self.assertEqual(res.status_code, 200, res.content[:200])
		ws = load_workbook(io.BytesIO(res.content)).active
		head, *rows = list(ws.iter_rows())
		names = [c.value for c in head]
		return [dict(zip(names, r)) for r in rows]

	def test_same_order_as_list_without_cancelled(self):
		self.configure(fee_enabled=True, fee_on_site=True, fees=self.fees())
		for age in (30, 9, 70, 12, 55, 16):
			self.register(age)
		self.sl(Registration.objects.first().id, 'cancel')
		listed = [p['reference'] for p in self.get(self.base, user=self.sportleiter).json() if p['status'] == 'AKTIV']
		rows = self.rows()
		self.assertEqual([r['Anmeldenummer'].value for r in rows], listed)
		self.assertEqual(len(rows), 5)
		self.assertEqual({r['Bezahlt'].value for r in rows}, {'nein'})
		self.assertEqual({float(r['Gebühr'].value) for r in rows}, {12.0, 6.0})

	def test_targets(self):
		self.configure()
		cancelled = self.register(30).json()['id']
		for age in (30, 30, 30, 30, 30, 9, 12):
			self.register(age)
		self.sl(cancelled, 'cancel')
		rows = self.rows()
		got = [(r['Entfernung'].value, r['Scheibe'].value, r['Position'].value) for r in rows]
		# 15 m (Schüler C), 18 m 80 cm (Schüler B), dann fünf Herren: höchstens vier je Scheibe
		self.assertEqual(got, [
			('15 m', 1, 'A'), ('18 m', 2, 'A'),
			('18 m', 3, 'A'), ('18 m', 3, 'B'), ('18 m', 3, 'C'), ('18 m', 3, 'D'), ('18 m', 4, 'A')])

	def test_shared_face(self):
		"""Freien: Recurve 70 m/122 cm gemeinsam, Compound 50 m/80er Spot je Schütze, Schüler C 15 m/80 cm gemeinsam."""
		self.configure(competition_type='WA_FREIEN')
		cb = Discipline.objects.get(code='CB').id
		for _ in range(5):
			self.register(30, discipline_id=cb)
		self.register(30)
		self.register(9)
		got = [(r['Entfernung'].value, r['Auflage/Pflock'].value, r['Scheibe'].value, r['Position'].value,
			r['Auflage gemeinsam'].value) for r in self.rows()]
		self.assertEqual(got, [
			('15 m', '80 cm', 1, 'A', 'ja'),
			*[('50 m', '80er Spot', 2, p, 'nein') for p in 'ABCD'], ('50 m', '80er Spot', 3, 'A', 'nein'),
			('70 m', '122 cm', 4, 'A', 'ja')])

	def test_small_faces_are_not_shared(self):
		"""Halle: Blankbogen Herren 18 m/40 cm und Recurve Spots je Schütze, Schüler A 18 m/60 cm gemeinsam."""
		self.configure()
		self.register(30, discipline_id=Discipline.objects.get(code='BB').id)
		self.register(30)
		self.register(14)
		got = [(r['Auflage/Pflock'].value, r['Auflage gemeinsam'].value) for r in self.rows()]
		self.assertEqual(got, [('60 cm', 'ja'), ('40 cm', 'nein'), ('Spots', 'nein')])

	def test_no_targets_for_field(self):
		self.configure(competition_type='FELD')
		self.register(30)
		row = self.rows()[0]
		self.assertEqual((row['Scheibe'].value, row['Position'].value), (None, None))

	def test_text_cells(self):
		self.configure()
		self.enter(archer=self.archer(last_name='=1+1', club_name='=HYPERLINK("http://x")\x07'))
		row = self.rows()[0]
		self.assertEqual((row['Nachname'].value, row['Nachname'].data_type), ('=1+1', 's'))
		self.assertEqual((row['Verein'].value, row['Verein'].data_type), ('=HYPERLINK("http://x")', 's'))
		self.assertEqual(row['Mitgliedsnr.'].value, '0012345678901234')

	def test_empty_and_rights(self):
		self.configure()
		self.assertEqual(self.rows(), [])
		self.assertEqual(self.export(user=self.fremd).status_code, 403)
		self.assertEqual(self.client.get(f'/api/tournaments/{self.t.id}/export/participants').status_code, 401)


class TournamentGuardTests(OrganizerBase):
	def test_moved_deadline_is_processed_again(self):
		self.configure(requires_document=True)
		self.register()
		self.close()
		self.assertEqual(process_deadline(self.t), 1)
		new = self.today + datetime.timedelta(days=3)
		self.assertEqual(self.configure(registration_deadline=new.isoformat()).status_code, 200)
		self.t.refresh_from_db()
		self.assertIsNone(self.t.deadline_processed_at)
		self.register()
		self.close()
		self.assertEqual(process_deadline(self.t), 1)

	def test_unchanged_deadline_keeps_reminder(self):
		Tournament.objects.filter(pk=self.t.pk).update(reminder_sent_at='2026-12-01T00:00:00Z')
		self.configure(registration_deadline=self.t.registration_deadline.isoformat())
		self.t.refresh_from_db()
		self.assertIsNotNone(self.t.reminder_sent_at)

	def test_cancelled_tournament_sends_no_rejections(self):
		self.configure(requires_document=True)
		self.register()
		self.configure(status='ABGESAGT')
		self.close()
		mail.outbox.clear()
		self.assertEqual(process_deadline(self.t), 0)
		self.assertEqual(mail.outbox, [])

	def test_registration_count_without_cancelled(self):
		self.configure()
		rid = self.register().json()['id']
		self.register()
		self.sl(rid, 'cancel')
		self.assertEqual(self.get(f'/api/tournaments/{self.t.id}', user=self.sportleiter).json()['registration_count'], 1)

	def test_delete_only_without_registrations(self):
		self.configure()
		self.register()
		url = f'/api/tournaments/{self.t.id}'
		res = self.delete(url, user=self.sportleiter)
		self.assertEqual(res.status_code, 400)
		self.assertIn('absagen', res.json()['detail'])
		Registration.objects.all().delete()
		self.assertEqual(self.delete(url, user=self.sportleiter).status_code, 204)

	def test_media_serves_only_logos(self):
		from backend.urls import _guarded_media_serve
		from django.http import Http404
		self.configure(requires_document=True)
		rid = self.register().json()['id']
		self.assertEqual(self.upload(rid, _jpeg_with_exif(), 'zettel.jpg').status_code, 200)
		name = Registration.objects.get(pk=rid).document.name
		self.assertTrue(name.endswith('.jpg'))
		root = Path(settings.MEDIA_ROOT)
		(root / 'verein_logos').mkdir(exist_ok=True)
		(root / 'verein_logos' / 'logo.webp').write_bytes(b'x')
		request = self.client.get('/api/config').wsgi_request
		self.assertEqual(_guarded_media_serve(request, 'verein_logos/logo.webp', settings.MEDIA_ROOT).status_code, 200)
		for path in (name, f'verein_logos/../{name}', f'./{name}', f'/{name}'):
			with self.assertRaises(Http404):
				_guarded_media_serve(request, path, settings.MEDIA_ROOT)
