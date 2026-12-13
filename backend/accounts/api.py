import uuid

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from ninja.errors import HttpError
from ninja_extra import api_controller, route
from ninja_jwt.authentication import JWTAuth
from ninja_jwt.tokens import RefreshToken

from backend.request_utils import get_client_ip, rate_limit_exceeded, rate_limit_record
from vereinsverwaltung.models import Region, Verein, VereinsEinladung

from . import captcha
from .mfa import (
    confirm_totp,
    create_email_challenge,
    create_totp_challenge,
    generate_totp_secret,
    get_mfa_method,
    get_totp_uri,
    verify_mfa_challenge,
)
from .models import MFAConfig
from .schemas import (
    CaptchaChallengeSchema,
    ChangePasswordSchema,
    EinladungInfoSchema,
    EinladungRegisterSchema,
    LoginSchema,
    MFAChallengeSchema,
    MFAVerifySchema,
    RegisterSchema,
    TOTPConfirmSchema,
    TOTPSetupSchema,
    TokenPairSchema,
    UpdateProfileSchema,
    UserSchema,
)

User = get_user_model()

SPORTLEITER = 'Sportleiter'

_REGISTER_RATE_LIMIT = 5
_REGISTER_RATE_WINDOW = 3600  # 1 Stunde
_CAPTCHA_RATE_LIMIT = 30
_CAPTCHA_RATE_WINDOW = 600  # 10 Minuten
_EINLADUNG_RATE_LIMIT = 30
_EINLADUNG_RATE_WINDOW = 600  # 10 Minuten


def _user_schema(user) -> dict:
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'is_staff': user.is_staff,
        'groups': list(user.groups.values_list('name', flat=True)),
        'permissions': sorted(user.get_all_permissions()),
        'mfa_method': get_mfa_method(user),
    }


def _tokens_for(user) -> dict:
    refresh = RefreshToken.for_user(user)
    return {'access': str(refresh.access_token), 'refresh': str(refresh)}


@api_controller('/auth', tags=['Auth'])
class AuthController:

    # ── Registration (Selbstregistrierung als Verein, aus Bennu) ───────────────

    @route.get('/captcha', response=CaptchaChallengeSchema, auth=None)
    def get_captcha(self, request):
        if not getattr(settings, 'ALLOW_REGISTRATION', False):
            raise HttpError(403, 'Registration is disabled')
        key = f'captcha_issue:{get_client_ip(request)}'
        if rate_limit_exceeded(key, _CAPTCHA_RATE_LIMIT):
            raise HttpError(429, 'Zu viele Anfragen. Bitte später erneut versuchen.')
        rate_limit_record(key, _CAPTCHA_RATE_WINDOW)
        if not settings.REGISTER_CAPTCHA_ENABLED:
            return {'enabled': False}
        return {'enabled': True, **captcha.create_challenge()}

    @route.post('/register', response=UserSchema, auth=None)
    def register(self, request, data: RegisterSchema):
        """Ein Sportleiter registriert sich und legt dabei seinen Verein an.

        Prüfreihenfolge: 403 (Registrierung aus) → 429 (Rate-Limit) → Captcha (400) → Daten.
        Benutzer, Verein, Zuordnung und Gruppe „Sportleiter“ entstehen atomar.
        """
        if not getattr(settings, 'ALLOW_REGISTRATION', False):
            raise HttpError(403, 'Registration is disabled')
        rl_key = f'register:{get_client_ip(request)}'
        if rate_limit_exceeded(rl_key, _REGISTER_RATE_LIMIT):
            raise HttpError(429, 'Zu viele Registrierungsversuche. Bitte später erneut versuchen.')
        if settings.REGISTER_CAPTCHA_ENABLED:
            captcha.verify_solution(data.captcha, data.website)

        # Case-insensitiv: „Gero“ und „gero“ gelten als derselbe Benutzername.
        if User.objects.filter(username__iexact=data.username).exists():
            raise HttpError(400, 'Username already taken')
        if User.objects.filter(email__iexact=data.email).exists():
            raise HttpError(400, 'Email already in use')
        try:
            validate_password(data.password)
        except DjangoValidationError as e:
            raise HttpError(400, ' '.join(e.messages))

        try:
            region = Region.objects.get(pk=data.region_id)
        except Region.DoesNotExist:
            raise HttpError(404, 'Region nicht gefunden.')
        if Region.objects.filter(region_uebergeordnet=region).exists():
            raise HttpError(400, 'Bitte wähle die unterste Region Deines Vereins (diese Region hat Unterregionen).')
        identifier = region.get_volles_kuerzel() + data.club_number
        if len(identifier) > 20:
            raise HttpError(400, f'Die Vereinsnummer ist zu lang (Kennung max. 20 Zeichen, hier {len(identifier)}).')
        if Verein.objects.filter(identifier=identifier).exists():
            raise HttpError(409, f'Die Vereinskennung „{identifier}“ ist bereits vergeben.')
        if Verein.objects.filter(region=region, name__iexact=data.club_name).exists():
            raise HttpError(
                409,
                'Ein Verein mit diesem Namen existiert in dieser Region bereits. Die Zuordnung zu '
                'einem bestehenden Verein erfolgt per Einladung durch dessen Sportleiter.',
            )

        with transaction.atomic():
            user = User.objects.create_user(username=data.username, email=data.email, password=data.password)
            verein = Verein.objects.create(name=data.club_name, identifier=identifier, region=region)
            verein.mitarbeiter.add(user)
            gruppe, _ = Group.objects.get_or_create(name=SPORTLEITER)
            user.groups.add(gruppe)
        rate_limit_record(rl_key, _REGISTER_RATE_WINDOW)
        return _user_schema(user)

    # ── Einladung (funktioniert auch bei ALLOW_REGISTRATION=False) ─────────────

    @staticmethod
    def _get_einladung(request, token: str) -> VereinsEinladung:
        key = f'einladung:{get_client_ip(request)}'
        if rate_limit_exceeded(key, _EINLADUNG_RATE_LIMIT):
            raise HttpError(429, 'Zu viele Anfragen. Bitte später erneut versuchen.')
        rate_limit_record(key, _EINLADUNG_RATE_WINDOW)
        try:
            einladung = VereinsEinladung.objects.select_related('verein').get(token=uuid.UUID(token))
        except (VereinsEinladung.DoesNotExist, ValueError):
            raise HttpError(404, 'Einladung nicht gefunden')
        if einladung.ist_abgelaufen():
            raise HttpError(410, 'Diese Einladung ist abgelaufen')
        return einladung

    @route.get('/einladung/{token}', response=EinladungInfoSchema, auth=None)
    def get_einladung(self, request, token: str):
        einladung = self._get_einladung(request, token)
        return {'email': einladung.email, 'club_name': einladung.verein.name, 'role': einladung.rolle}

    @route.post('/einladung/{token}/registrieren', response=UserSchema, auth=None)
    def register_via_einladung(self, request, token: str, data: EinladungRegisterSchema):
        einladung = self._get_einladung(request, token)
        if User.objects.filter(username__iexact=data.username).exists():
            raise HttpError(400, 'Username already taken')
        if User.objects.filter(email__iexact=einladung.email).exists():
            raise HttpError(400, 'Email already in use')
        try:
            validate_password(data.password)
        except DjangoValidationError as e:
            raise HttpError(400, ' '.join(e.messages))

        with transaction.atomic():
            user = User.objects.create_user(
                username=data.username, email=einladung.email, password=data.password,
            )
            gruppe, _ = Group.objects.get_or_create(name=einladung.rolle)
            user.groups.add(gruppe)
            einladung.verein.mitarbeiter.add(user)
            einladung.delete()
        return _user_schema(user)

    # ── MFA login flow ───────────────────────────────────────────────────────

    @route.post('/login', response=MFAChallengeSchema, auth=None)
    def login(self, request, data: LoginSchema):
        user = authenticate(request, username=data.username, password=data.password)
        if user is None or not user.is_active:
            raise HttpError(401, 'Invalid credentials')

        method = get_mfa_method(user)
        challenge = (
            create_email_challenge(user) if method == 'email' else create_totp_challenge(user)
        )
        return {'mfa_token': challenge.token, 'method': method}

    @route.post('/mfa/verify', response=TokenPairSchema, auth=None)
    def mfa_verify(self, request, data: MFAVerifySchema):
        user = verify_mfa_challenge(data.mfa_token, data.pin)
        if user is None:
            raise HttpError(401, 'Invalid or expired code')
        return _tokens_for(user)

    # ── Authenticated endpoints ───────────────────────────────────────────────

    @route.get('/me', response=UserSchema, auth=JWTAuth())
    def me(self, request):
        return _user_schema(request.user)

    @route.patch('/profile', response=UserSchema, auth=JWTAuth())
    def update_profile(self, request, data: UpdateProfileSchema):
        user = request.user
        if data.email and data.email != user.email:
            if User.objects.filter(email=data.email).exclude(pk=user.pk).exists():
                raise HttpError(400, 'Email already in use')
            user.email = data.email
            user.save()
        return _user_schema(user)

    @route.post('/change-password', auth=JWTAuth())
    def change_password(self, request, data: ChangePasswordSchema):
        user = request.user
        if not user.check_password(data.current_password):
            raise HttpError(400, 'Current password is incorrect')
        try:
            validate_password(data.new_password)
        except DjangoValidationError as e:
            raise HttpError(400, ' '.join(e.messages))
        user.set_password(data.new_password)
        user.save()
        return {'detail': 'ok'}

    # ── TOTP management ───────────────────────────────────────────────────────

    @route.post('/totp/setup', response=TOTPSetupSchema, auth=JWTAuth())
    def totp_setup(self, request):
        """Generate a new TOTP secret (not yet enabled). Call totp/confirm to activate."""
        user = request.user
        secret = generate_totp_secret()
        cfg, _ = MFAConfig.objects.get_or_create(user=user)
        cfg.totp_secret = secret
        cfg.totp_enabled = False
        cfg.save()
        return {'secret': secret, 'uri': get_totp_uri(user, secret)}

    @route.post('/totp/confirm', auth=JWTAuth())
    def totp_confirm(self, request, data: TOTPConfirmSchema):
        """Verify the TOTP code and enable TOTP for this account."""
        user = request.user
        try:
            cfg = user.mfa_config
        except MFAConfig.DoesNotExist:
            raise HttpError(400, 'Run totp/setup first')
        if not cfg.totp_secret:
            raise HttpError(400, 'Run totp/setup first')
        if not confirm_totp(user, cfg.totp_secret, data.pin):
            raise HttpError(400, 'Invalid code')
        cfg.totp_enabled = True
        cfg.save()
        return {'detail': 'ok', 'mfa_method': 'totp'}

    @route.delete('/totp', auth=JWTAuth())
    def totp_disable(self, request):
        """Disable TOTP; the account reverts to email-based MFA."""
        user = request.user
        try:
            cfg = user.mfa_config
            cfg.totp_secret = ''
            cfg.totp_enabled = False
            cfg.save()
        except MFAConfig.DoesNotExist:
            pass
        return {'detail': 'ok', 'mfa_method': 'email'}
