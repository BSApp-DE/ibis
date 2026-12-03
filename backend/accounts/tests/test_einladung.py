"""Einladung weiterer Sportleiter per E-Mail (aus Bennu)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from tests_base import BaseAPITestCase
from vereinsverwaltung.models import VereinsEinladung

User = get_user_model()


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', ALLOW_REGISTRATION=False,
)
class EinladungTests(BaseAPITestCase):

    def setUp(self):
        super().setUp()
        cache.clear()
        _, _, blatt = self.make_region_tree()
        self.verein = self.make_verein(blatt)
        self.sportleiter = self.make_sportleiter(self.verein)

    def einladen(self, email='neu@test.de', user=None, verein=None):
        verein = verein or self.verein
        return self.post_json(f'/api/vereine/{verein.id}/einladen', {'email': email}, user or self.sportleiter)

    def test_einladung_versendet_mail(self):
        res = self.einladen()
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['status'], 'eingeladen')
        einladung = VereinsEinladung.objects.get(email='neu@test.de')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(str(einladung.token), mail.outbox[0].body)

    def test_bestehender_user_wird_direkt_zugeordnet(self):
        other = self.make_user('anna', email='anna@test.de')
        res = self.einladen('ANNA@test.de')
        self.assertEqual(res.json()['status'], 'zugeordnet')
        self.assertIn(other, self.verein.mitarbeiter.all())
        self.assertTrue(other.groups.filter(name='Sportleiter').exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_fremder_verein_verboten(self):
        fremd = self.make_verein(self.verein.region, name='Fremd', identifier='DWTST002')
        self.assertEqual(self.einladen(verein=fremd).status_code, 403)

    def test_ohne_rolle_verboten(self):
        self.assertEqual(self.einladen(user=self.make_user('niemand')).status_code, 403)

    def test_ungueltige_rolle(self):
        res = self.post_json(
            f'/api/vereine/{self.verein.id}/einladen', {'email': 'x@test.de', 'role': 'Admin'}, self.sportleiter,
        )
        self.assertEqual(res.status_code, 400)

    def test_registrieren_ueber_token_auch_ohne_allow_registration(self):
        self.einladen()
        token = VereinsEinladung.objects.get().token
        info = self.get(f'/api/auth/einladung/{token}')
        self.assertEqual(info.status_code, 200)
        self.assertEqual(info.json(), {'email': 'neu@test.de', 'club_name': 'SV Test', 'role': 'Sportleiter'})

        res = self.post_json(f'/api/auth/einladung/{token}/registrieren', {
            'username': 'neu', 'password': 'Sicher-Passwort-42', 'password_confirm': 'Sicher-Passwort-42',
        })
        self.assertEqual(res.status_code, 200, res.content)
        user = User.objects.get(username='neu')
        self.assertEqual(user.email, 'neu@test.de')
        self.assertIn(user, self.verein.mitarbeiter.all())
        self.assertTrue(user.groups.filter(name='Sportleiter').exists())
        self.assertFalse(VereinsEinladung.objects.exists())

    def test_abgelaufene_einladung(self):
        self.einladen()
        einladung = VereinsEinladung.objects.get()
        VereinsEinladung.objects.filter(pk=einladung.pk).update(erstellt_am=timezone.now() - timedelta(days=8))
        self.assertEqual(self.get(f'/api/auth/einladung/{einladung.token}').status_code, 410)

    def test_unbekannter_token(self):
        self.assertEqual(self.get('/api/auth/einladung/kein-uuid').status_code, 404)
        self.assertEqual(self.get('/api/auth/einladung/00000000-0000-0000-0000-000000000000').status_code, 404)

    def test_einladungen_auflisten_und_widerrufen(self):
        self.einladen()
        res = self.get(f'/api/vereine/{self.verein.id}/einladungen', self.sportleiter)
        self.assertEqual(len(res.json()), 1)
        einladung_id = res.json()[0]['id']
        res = self.delete(f'/api/vereine/{self.verein.id}/einladungen/{einladung_id}', self.sportleiter)
        self.assertEqual(res.status_code, 204)
        self.assertFalse(VereinsEinladung.objects.exists())

    def test_erneute_einladung_erzeugt_neuen_token(self):
        self.einladen()
        alt = VereinsEinladung.objects.get().token
        self.einladen()
        self.assertNotEqual(VereinsEinladung.objects.get().token, alt)
