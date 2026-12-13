"""Vereins-API: Scoping Sportleiter/Admin, Pflege der Vereinsdaten, Logo, Benutzer, Regionen."""
import io
import shutil
import tempfile

from django.test import override_settings
from django.test.client import MULTIPART_CONTENT, BOUNDARY, encode_multipart
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from tests_base import BaseAPITestCase
from tournaments.models import Tournament
from vereinsverwaltung.models import Verein

_MEDIA = tempfile.mkdtemp()


def _png(size=(20, 20)) -> bytes:
    buf = io.BytesIO()
    Image.new('RGBA', size, (255, 0, 0, 255)).save(buf, format='PNG')
    return buf.getvalue()


@override_settings(MEDIA_ROOT=_MEDIA)
class VereinApiTests(BaseAPITestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(_MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.root, self.mitte, self.blatt = self.make_region_tree()
        self.verein = self.make_verein(self.blatt)
        self.fremd = self.make_verein(self.blatt, name='Fremd', identifier='DWTST002')
        self.sportleiter = self.make_sportleiter(self.verein)
        self.staff = self.make_staff()

    # ── Lesen ────────────────────────────────────────────────────────────────

    def test_unauthenticated(self):
        self.assertEqual(self.get('/api/vereine').status_code, 401)

    def test_sportleiter_sieht_nur_eigenen_verein(self):
        res = self.get('/api/vereine', self.sportleiter)
        self.assertEqual([v['id'] for v in res.json()], [self.verein.id])
        self.assertEqual(res.json()[0]['region_full_abbreviation'], 'DWTST')

    def test_staff_sieht_alle(self):
        self.assertEqual(len(self.get('/api/vereine', self.staff).json()), 2)

    def test_ohne_recht_verboten(self):
        self.assertEqual(self.get('/api/vereine', self.make_user('x')).status_code, 403)

    def test_fremder_verein_detail_verboten(self):
        self.assertEqual(self.get(f'/api/vereine/{self.fremd.id}', self.sportleiter).status_code, 403)

    def test_not_found(self):
        self.assertEqual(self.get('/api/vereine/9999', self.staff).status_code, 404)

    # ── Bearbeiten ───────────────────────────────────────────────────────────

    def test_sportleiter_pflegt_vereinsdaten(self):
        res = self.patch_json(f'/api/vereine/{self.verein.id}', {
            'website': 'https://bsv.example', 'email': 'info@bsv.example', 'founded': 1950,
            'description': '<p>Hallo</p><script>alert(1)</script>',
        }, self.sportleiter)
        self.assertEqual(res.status_code, 200, res.content)
        self.verein.refresh_from_db()
        self.assertEqual(self.verein.gegruendet, 1950)
        self.assertNotIn('<script>', self.verein.description)

    def test_sportleiter_darf_name_kennung_region_nicht_aendern(self):
        for body in ({'name': 'Neu'}, {'identifier': 'X1'}, {'region_id': self.blatt.id}):
            res = self.patch_json(f'/api/vereine/{self.verein.id}', body, self.sportleiter)
            self.assertEqual(res.status_code, 403, body)

    def test_sportleiter_fremder_verein_verboten(self):
        res = self.patch_json(f'/api/vereine/{self.fremd.id}', {'website': ''}, self.sportleiter)
        self.assertEqual(res.status_code, 403)

    def test_staff_aendert_kennung_duplikat(self):
        res = self.patch_json(f'/api/vereine/{self.verein.id}', {'identifier': 'DWTST002'}, self.staff)
        self.assertEqual(res.status_code, 409)

    def test_gruendungsjahr_validierung(self):
        res = self.patch_json(f'/api/vereine/{self.verein.id}', {'founded': 3000}, self.sportleiter)
        self.assertEqual(res.status_code, 422)

    # ── Anlegen / Löschen ────────────────────────────────────────────────────

    def test_nur_staff_legt_an(self):
        body = {'name': 'Neu', 'identifier': 'DWTST003', 'region_id': self.blatt.id}
        self.assertEqual(self.post_json('/api/vereine', body, self.sportleiter).status_code, 403)
        self.assertEqual(self.post_json('/api/vereine', body, self.staff).status_code, 200)
        self.assertEqual(self.post_json('/api/vereine', body, self.staff).status_code, 409)

    def test_anlegen_nur_unterste_region(self):
        body = {'name': 'Neu', 'identifier': 'DWT1', 'region_id': self.mitte.id}
        self.assertEqual(self.post_json('/api/vereine', body, self.staff).status_code, 400)

    def test_nur_staff_loescht(self):
        self.assertEqual(self.delete(f'/api/vereine/{self.fremd.id}', self.sportleiter).status_code, 403)
        self.assertEqual(self.delete(f'/api/vereine/{self.fremd.id}', self.staff).status_code, 204)
        self.assertFalse(Verein.objects.filter(pk=self.fremd.pk).exists())

    # ── Logo ─────────────────────────────────────────────────────────────────

    def _upload(self, verein, content, name='logo.png', content_type='image/png', user=None):
        body = encode_multipart(BOUNDARY, {'logo': SimpleUploadedFile(name, content, content_type=content_type)})
        return self.client.patch(
            f'/api/vereine/{verein.id}/logo', data=body, content_type=MULTIPART_CONTENT,
            **self.auth(user or self.sportleiter),
        )

    def test_logo_upload_wird_webp(self):
        res = self._upload(self.verein, _png())
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(res.json()['logo_url'].endswith('.webp'))

    def test_logo_getarnte_datei_abgelehnt(self):
        res = self._upload(self.verein, b'<html><script>alert(1)</script></html>', name='evil.png')
        self.assertEqual(res.status_code, 400)

    def test_logo_falscher_typ(self):
        res = self._upload(self.verein, b'<svg/>', name='x.svg', content_type='image/svg+xml')
        self.assertEqual(res.status_code, 400)

    def test_logo_fremder_verein(self):
        self.assertEqual(self._upload(self.fremd, _png()).status_code, 403)

    def test_logo_wird_verkleinert(self):
        res = self._upload(self.verein, _png((2000, 1000)))
        self.assertEqual(res.status_code, 200)
        self.verein.refresh_from_db()
        with Image.open(self.verein.logo.path) as img:
            self.assertEqual(max(img.size), 1000)

    def test_verein_mit_turnieren_nicht_loeschbar(self):
        Tournament.objects.create(
            verein=self.verein, title='T', competition_type='HALLE', date_from='2027-01-10', date_to='2027-01-10',
            registration_deadline='2027-01-05', location='Halle',
        )
        res = self.delete(f'/api/vereine/{self.verein.id}', self.staff)
        self.assertEqual(res.status_code, 400)
        self.assertIn('Turniere', res.json()['detail'])
        self.assertTrue(Verein.objects.filter(pk=self.verein.pk).exists())

    def test_logo_loeschen(self):
        self._upload(self.verein, _png())
        self.assertEqual(self.delete(f'/api/vereine/{self.verein.id}/logo', self.sportleiter).status_code, 204)
        self.verein.refresh_from_db()
        self.assertFalse(self.verein.logo)

    # ── Benutzer ─────────────────────────────────────────────────────────────

    def test_benutzer_liste_und_entfernen(self):
        kollege = self.make_sportleiter(self.verein, username='kollege')
        res = self.get(f'/api/vereine/{self.verein.id}/benutzer', self.sportleiter)
        self.assertEqual({u['username'] for u in res.json()}, {'sportleiter', 'kollege'})
        res = self.delete(f'/api/vereine/{self.verein.id}/benutzer/{kollege.id}', self.sportleiter)
        self.assertEqual(res.status_code, 204)
        self.assertNotIn(kollege, self.verein.mitarbeiter.all())

    def test_sich_selbst_entfernen_verboten(self):
        res = self.delete(f'/api/vereine/{self.verein.id}/benutzer/{self.sportleiter.id}', self.sportleiter)
        self.assertEqual(res.status_code, 400)

    def test_benutzer_hinzufuegen_nur_staff(self):
        other = self.make_user('other')
        url = f'/api/vereine/{self.verein.id}/benutzer/{other.id}'
        self.assertEqual(self.post_json(url, {}, self.sportleiter).status_code, 403)
        self.assertEqual(self.post_json(url, {}, self.staff).status_code, 204)

    # ── Regionen ─────────────────────────────────────────────────────────────

    def test_public_regionen_leaf_only(self):
        res = self.get('/api/public/regionen', leaf_only='true')
        self.assertEqual(res.status_code, 200)
        self.assertEqual([(r['name'], r['full_abbreviation']) for r in res.json()], [('Stuttgart', 'DWTST')])

    def test_regionen_mit_recht(self):
        self.assertEqual(len(self.get('/api/regionen', self.sportleiter).json()), 3)
        self.assertEqual(self.get('/api/regionen', self.make_user('x')).status_code, 403)
