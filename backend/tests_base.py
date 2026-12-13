"""Gemeinsame Basisklasse und Fixtures für API-Tests (nach Bennu `tests_base.py`)."""
import json

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client, TestCase
from ninja_jwt.tokens import RefreshToken

from vereinsverwaltung.models import Region, Verein

User = get_user_model()

SPORTLEITER_PERMS = ('manage_own_verein', 'view_verein', 'change_verein', 'view_region')
TOURNAMENT_PERMS = ('view_tournament', 'add_tournament', 'change_tournament', 'delete_tournament')


class BaseAPITestCase(TestCase):

    def setUp(self):
        self.client = Client()

    # ── User ─────────────────────────────────────────────────────────────────

    def make_user(self, username='user', password='Testpass123!', email='', **kwargs):
        return User.objects.create_user(
            username=username, password=password, email=email or f'{username}@test.de', **kwargs,
        )

    def make_staff(self, username='staff'):
        return self.make_user(username=username, is_staff=True)

    def make_sportleiter(self, verein, username='sportleiter'):
        """User mit Gruppe „Sportleiter“ (Rechte wie seed_roles) und Zuordnung zum Verein."""
        group, _ = Group.objects.get_or_create(name='Sportleiter')
        group.permissions.set(
            Permission.objects.filter(
                content_type__app_label='vereinsverwaltung', codename__in=SPORTLEITER_PERMS,
            )
            | Permission.objects.filter(
                content_type__app_label='tournaments', codename__in=TOURNAMENT_PERMS,
            )
        )
        user = self.make_user(username=username)
        user.groups.add(group)
        verein.mitarbeiter.add(user)
        return User.objects.get(pk=user.pk)

    def auth(self, user):
        token = RefreshToken.for_user(user)
        return {'HTTP_AUTHORIZATION': f'Bearer {token.access_token}'}

    # ── HTTP ─────────────────────────────────────────────────────────────────

    def post_json(self, url, data, user=None):
        headers = self.auth(user) if user else {}
        return self.client.post(url, data=json.dumps(data), content_type='application/json', **headers)

    def patch_json(self, url, data, user=None):
        headers = self.auth(user) if user else {}
        return self.client.patch(url, data=json.dumps(data), content_type='application/json', **headers)

    def get(self, url, user=None, **params):
        headers = self.auth(user) if user else {}
        return self.client.get(url, data=params, **headers)

    def delete(self, url, user=None):
        headers = self.auth(user) if user else {}
        return self.client.delete(url, **headers)

    # ── Fixtures ─────────────────────────────────────────────────────────────

    def make_region_tree(self):
        """DSB (D) → Württemberg (WT) → Stuttgart (ST); liefert (root, mitte, blatt)."""
        root = Region.objects.create(region_name='DSB', region_kuerzel='D', region_typ='Bundesverband')
        mitte = Region.objects.create(
            region_name='Württemberg', region_kuerzel='WT', region_typ='Landesverband',
            region_uebergeordnet=root,
        )
        blatt = Region.objects.create(
            region_name='Stuttgart', region_kuerzel='ST', region_typ='Bezirk',
            region_uebergeordnet=mitte,
        )
        return root, mitte, blatt

    def make_verein(self, region, name='SV Test', identifier='DWTST001'):
        return Verein.objects.create(name=name, identifier=identifier, region=region)
