"""Anmeldung: Passwort + Code, Code erneut senden, Sperre nach Fehlversuchen (nach Bennu)."""
import re
from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from accounts.models import MFAChallenge
from tests_base import BaseAPITestCase

PW = 'Testpass123!'


class LoginTests(BaseAPITestCase):

    def setUp(self):
        super().setUp()
        cache.clear()
        self.user = self.make_user('robin')

    def login(self, username='robin', password=PW):
        return self.post_json('/api/auth/login', {'username': username, 'password': password})

    def verify(self, token, pin):
        return self.post_json('/api/auth/mfa/verify', {'mfa_token': token, 'pin': pin})

    def resend(self, token):
        return self.post_json('/api/auth/mfa/resend', {'mfa_token': token})

    def code(self):
        return re.search(r'\b(\d{6})\b', mail.outbox[-1].body)[1]

    def wrong(self):
        return '000000' if self.code() != '000000' else '111111'

    def test_login_with_code(self):
        token = self.login(' Robin ').json()['mfa_token']
        self.assertEqual(mail.outbox[-1].to, ['robin@test.de'])
        self.assertIn(self.code(), mail.outbox[-1].alternatives[0][0])
        self.assertEqual(self.verify(token, f' {self.code()} ').status_code, 200)
        self.assertEqual(self.verify(token, self.code()).status_code, 401)  # nur einmal

    def test_resend_replaces_code(self):
        token = self.login().json()['mfa_token']
        old = self.code()
        self.assertEqual(self.resend(token).status_code, 200)
        self.assertEqual(len(mail.outbox), 2)
        new = self.code()
        if new != old:
            self.assertEqual(self.verify(token, old).status_code, 401)
        self.assertEqual(self.verify(token, new).status_code, 200)
        self.assertEqual(self.resend(token).status_code, 410)

    def test_resend_limit(self):
        token = self.login().json()['mfa_token']
        self.assertEqual([self.resend(token).status_code for _ in range(4)], [200, 200, 200, 429])

    def test_resend_gives_no_extra_guesses(self):
        token = self.login().json()['mfa_token']
        self.verify(token, self.wrong())
        self.verify(token, self.wrong())
        self.resend(token)
        self.verify(token, self.wrong())
        self.assertEqual(self.verify(token, self.code()).status_code, 401)
        self.assertEqual(self.resend(token).status_code, 410)

    def test_resend_needs_running_email_login(self):
        self.assertEqual(self.resend('unbekannt').status_code, 410)
        token = self.login().json()['mfa_token']
        MFAChallenge.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.resend(token).status_code, 410)
        totp = MFAChallenge.objects.create(user=self.user, token='t', method='totp', expires_at=timezone.now() + timedelta(minutes=5))
        self.assertEqual(self.resend(totp.token).status_code, 410)
        self.assertEqual(len(mail.outbox), 1)

    def test_blocked_after_failures(self):
        for _ in range(10):
            self.assertEqual(self.login(password='falsch').status_code, 401)
        self.assertEqual(self.login().status_code, 429)
        self.make_staff()
        res = self.client.post('/django-admin/login/', {'username': 'staff', 'password': PW})
        self.assertEqual(res.status_code, 429)

    def test_django_admin_counts_failures_and_asks_for_code(self):
        self.make_staff()
        self.client.post('/django-admin/login/', {'username': 'staff', 'password': 'falsch'})
        self.assertEqual(cache.get('login_fail:127.0.0.1'), 1)
        res = self.client.post('/django-admin/login/', {'username': 'Staff', 'password': PW})
        self.assertEqual(res.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        res = self.client.post('/django-admin/login/', {'pin': self.code()})
        self.assertEqual(res.status_code, 302)
        self.assertIn('_auth_user_id', self.client.session)
