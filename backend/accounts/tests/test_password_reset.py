"""„Passwort vergessen“: Link, Einmaligkeit, Ablauf, keine Kontoauskunft, Sitzungen beenden, zweiter Faktor bleibt."""
import re
from datetime import timedelta
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from ninja_jwt.tokens import RefreshToken

from tests_base import BaseAPITestCase

NEU = 'Ganz-Neu-2027!'


class PasswordResetTests(BaseAPITestCase):

    def setUp(self):
        super().setUp()
        cache.clear()
        self.user = self.make_user('robin', email='robin@test.de')

    def ask(self, identifier):
        return self.post_json('/api/auth/password-reset/request', {'identifier': identifier})

    def link(self):
        url = re.search(r'http\S+/passwort-neu\?\S+', mail.outbox[-1].body)[0]
        q = parse_qs(urlparse(url).query)
        return {'uid': q['uid'][0], 'token': q['token'][0]}

    def confirm(self, link, password=NEU, confirm=None):
        return self.post_json('/api/auth/password-reset/confirm', {
            **link, 'password': password, 'password_confirm': confirm or password})

    def login(self, password):
        return self.post_json('/api/auth/login', {'username': 'robin', 'password': password})

    def test_reset_by_username_or_email(self):
        for identifier in ('robin', 'ROBIN@test.de', ' Robin '):
            mail.outbox.clear()
            self.assertEqual(self.ask(identifier).status_code, 200)
            self.assertEqual(mail.outbox[0].to, ['robin@test.de'], identifier)
        self.assertEqual(self.confirm(self.link()).status_code, 200)
        self.assertIn('geändert', mail.outbox[-1].subject)
        self.assertEqual(self.login('Testpass123!').status_code, 401)
        res = self.login(NEU)
        self.assertEqual(res.status_code, 200)
        self.assertNotIn('access', res.json())  # zweiter Faktor weiterhin nötig

    def test_same_answer_for_unknown_and_inactive(self):
        known = self.ask('robin')
        self.make_user('weg', is_active=False)
        mail.outbox.clear()
        for identifier in ('niemand', 'niemand@test.de', 'weg'):
            res = self.ask(identifier)
            self.assertEqual((res.status_code, res.json()), (200, known.json()))
        self.assertEqual(mail.outbox, [])

    def test_mail_failure_is_not_visible(self):
        with mock.patch('accounts.password_reset.send_branded_mail', side_effect=OSError), self.assertLogs('accounts', 'ERROR'):
            self.assertEqual(self.ask('robin').status_code, 200)

    def test_link_works_once(self):
        self.ask('robin')
        link = self.link()
        self.assertEqual(self.confirm(link).status_code, 200)
        self.assertEqual(self.confirm(link, 'Noch-Neuer-2027!').status_code, 410)

    def test_bad_password_keeps_link(self):
        self.ask('robin')
        link = self.link()
        self.assertEqual(self.confirm(link, '12345').status_code, 400)
        self.assertEqual(self.confirm(link, 'robin@test.de').status_code, 400)  # zu ähnlich zur E-Mail
        self.assertEqual(self.confirm(link, NEU, 'anders').status_code, 422)
        self.assertEqual(self.login('Testpass123!').status_code, 200)
        self.assertEqual(self.confirm(link).status_code, 200)

    def test_invalid_foreign_and_expired_links(self):
        self.ask('robin')
        link = self.link()
        self.ask(self.make_user('zweit').username)
        other = self.link()
        for bad in ({**link, 'token': 'x-y'}, {**link, 'uid': '!!'}, {**link, 'uid': ''}, {'uid': other['uid'], 'token': link['token']}):
            self.assertEqual(self.confirm(bad).status_code, 410, bad)
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 3600)
        later = timezone.localtime().replace(tzinfo=None) + timedelta(minutes=61)
        with mock.patch.object(type(default_token_generator), '_now', return_value=later):
            self.assertEqual(self.confirm(link).status_code, 410)

    def test_ends_all_sessions_including_rotated(self):
        refresh = str(RefreshToken.for_user(self.user))
        rotated = self.post_json('/api/token/refresh', {'refresh': refresh}).json()['refresh']
        second = str(RefreshToken.for_user(self.user))
        other = str(RefreshToken.for_user(self.make_user('zweit')))
        pending = self.login('Testpass123!').json()['mfa_token']
        self.ask('robin')
        self.assertEqual(self.confirm(self.link()).status_code, 200)
        for token in (rotated, second):
            self.assertEqual(self.post_json('/api/token/refresh', {'refresh': token}).status_code, 401)
        self.assertEqual(self.post_json('/api/token/refresh', {'refresh': other}).status_code, 200)
        self.user.mfa_challenges.get(token=pending, used=True)

    def test_limits(self):
        for _ in range(5):
            self.assertEqual(self.ask('robin').status_code, 200)
        self.assertEqual(len(mail.outbox), 3)  # je Konto höchstens drei Mails pro Stunde
        for i in range(5):
            self.ask(f'x{i}')
        self.assertEqual(self.ask('y').status_code, 429)
