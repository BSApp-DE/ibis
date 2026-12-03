"""Selbstregistrierung als Verein (aus Bennu Issue #79/#85)."""
import hashlib
import time
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings

from accounts import captcha
from tests_base import BaseAPITestCase
from vereinsverwaltung.models import Verein

User = get_user_model()
URL = '/api/auth/register'


def _solve(challenge: dict) -> dict:
    nonce = 0
    while True:
        digest = hashlib.sha256(f'{challenge["salt"]}{nonce}'.encode()).digest()
        if captcha._leading_zero_bits(digest) >= challenge['difficulty']:
            return {**challenge, 'nonce': str(nonce)}
        nonce += 1


@override_settings(ALLOW_REGISTRATION=True, REGISTER_CAPTCHA_ENABLED=False)
class RegisterVereinTests(BaseAPITestCase):

    def setUp(self):
        super().setUp()
        cache.clear()
        self.root, self.mitte, self.blatt = self.make_region_tree()

    def payload(self, **overrides):
        data = {
            'username': 'neuer', 'email': 'neuer@test.de',
            'password': 'Sicher-Passwort-42', 'password_confirm': 'Sicher-Passwort-42',
            'club_name': 'BSV Neustadt', 'club_number': 'abc12', 'region_id': self.blatt.id,
        }
        data.update(overrides)
        return data

    def test_legt_user_verein_und_sportleiter_an(self):
        res = self.post_json(URL, self.payload())
        self.assertEqual(res.status_code, 200, res.content)
        user = User.objects.get(username='neuer')
        verein = Verein.objects.get(identifier='DWTSTABC12')  # Kürzel + großgeschriebene Nummer
        self.assertIn(user, verein.mitarbeiter.all())
        self.assertTrue(user.groups.filter(name='Sportleiter').exists())
        self.assertIn('Sportleiter', res.json()['groups'])

    @override_settings(ALLOW_REGISTRATION=False)
    def test_registrierung_abgeschaltet(self):
        self.assertEqual(self.post_json(URL, self.payload()).status_code, 403)

    def test_region_mit_unterregionen_abgelehnt(self):
        res = self.post_json(URL, self.payload(region_id=self.mitte.id))
        self.assertEqual(res.status_code, 400)
        self.assertFalse(User.objects.filter(username='neuer').exists())

    def test_unbekannte_region(self):
        self.assertEqual(self.post_json(URL, self.payload(region_id=9999)).status_code, 404)

    def test_kennung_bereits_vergeben(self):
        self.make_verein(self.blatt, name='Anderer', identifier='DWTSTABC12')
        res = self.post_json(URL, self.payload())
        self.assertEqual(res.status_code, 409)
        self.assertFalse(User.objects.filter(username='neuer').exists())

    def test_gleicher_name_in_region(self):
        self.make_verein(self.blatt, name='bsv neustadt', identifier='DWTST999')
        self.assertEqual(self.post_json(URL, self.payload()).status_code, 409)

    def test_ungueltige_vereinsnummer(self):
        self.assertEqual(self.post_json(URL, self.payload(club_number='AB-12')).status_code, 422)

    def test_benutzername_case_insensitiv(self):
        self.make_user('Neuer')
        self.assertEqual(self.post_json(URL, self.payload()).status_code, 400)

    def test_rate_limit(self):
        for i in range(5):
            res = self.post_json(URL, self.payload(
                username=f'u{i}', email=f'u{i}@test.de', club_name=f'Verein {i}', club_number=f'N{i}',
            ))
            self.assertEqual(res.status_code, 200, res.content)
        res = self.post_json(URL, self.payload(username='u9', email='u9@test.de', club_number='N9'))
        self.assertEqual(res.status_code, 429)


@override_settings(
    ALLOW_REGISTRATION=True, REGISTER_CAPTCHA_ENABLED=True,
    REGISTER_CAPTCHA_DIFFICULTY=4, REGISTER_CAPTCHA_MIN_SECONDS=3,
)
class RegisterCaptchaTests(BaseAPITestCase):

    def setUp(self):
        super().setUp()
        cache.clear()
        _, _, self.blatt = self.make_region_tree()

    def payload(self, **extra):
        return {
            'username': 'neuer', 'email': 'neuer@test.de',
            'password': 'Sicher-Passwort-42', 'password_confirm': 'Sicher-Passwort-42',
            'club_name': 'BSV Neustadt', 'club_number': 'N1', 'region_id': self.blatt.id, **extra,
        }

    def _challenge(self):
        res = self.get('/api/auth/captcha')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.pop('enabled'))
        return data

    def test_gueltige_loesung(self):
        challenge = self._challenge()
        with mock.patch('accounts.captcha.time.time', return_value=time.time() + 5):
            res = self.post_json(URL, self.payload(captcha=_solve(challenge), website=''))
        self.assertEqual(res.status_code, 200, res.content)

    def test_ohne_loesung(self):
        self.assertEqual(self.post_json(URL, self.payload()).status_code, 400)

    def test_honeypot_gefuellt(self):
        challenge = self._challenge()
        with mock.patch('accounts.captcha.time.time', return_value=time.time() + 5):
            res = self.post_json(URL, self.payload(captcha=_solve(challenge), website='http://spam'))
        self.assertEqual(res.status_code, 400)

    def test_zu_schnell_abgeschickt(self):
        res = self.post_json(URL, self.payload(captcha=_solve(self._challenge())))
        self.assertEqual(res.status_code, 400)

    def test_manipulierte_schwierigkeit(self):
        challenge = self._challenge()
        challenge['difficulty'] = 1
        with mock.patch('accounts.captcha.time.time', return_value=time.time() + 5):
            res = self.post_json(URL, self.payload(captcha=_solve(challenge)))
        self.assertEqual(res.status_code, 400)

    def test_replay_abgelehnt(self):
        solution = _solve(self._challenge())
        with mock.patch('accounts.captcha.time.time', return_value=time.time() + 5):
            self.assertEqual(self.post_json(URL, self.payload(captcha=solution)).status_code, 200)
            res = self.post_json(URL, self.payload(
                captcha=solution, username='zweiter', email='z@test.de', club_number='N2',
                club_name='Anderer Verein',
            ))
        self.assertEqual(res.status_code, 400)

    @override_settings(ALLOW_REGISTRATION=False)
    def test_captcha_bei_abgeschalteter_registrierung(self):
        self.assertEqual(self.get('/api/auth/captcha').status_code, 403)
