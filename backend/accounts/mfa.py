import secrets
import string

import pyotp
from django.conf import settings
from django.utils import timezone

from backend.mail_utils import send_branded_mail

from .models import MFAChallenge, MFAConfig

_EXPIRY = getattr(settings, 'MFA_CHALLENGE_EXPIRY_MINUTES', 5)
_APP_NAME = getattr(settings, 'MFA_APP_NAME', 'WebApp')


def get_mfa_method(user) -> str:
    try:
        cfg = user.mfa_config
        if cfg.totp_enabled and cfg.totp_secret:
            return MFAChallenge.METHOD_TOTP
    except MFAConfig.DoesNotExist:
        pass
    return MFAChallenge.METHOD_EMAIL


def _new_challenge(user, method: str, pin: str = '') -> MFAChallenge:
    MFAChallenge.objects.filter(user=user, used=False).update(used=True)
    return MFAChallenge.objects.create(
        token=secrets.token_urlsafe(32),
        user=user,
        pin=pin,
        method=method,
        expires_at=timezone.now() + timezone.timedelta(minutes=_EXPIRY),
    )


def _new_pin() -> str:
    return ''.join(secrets.choice(string.digits) for _ in range(6))


def create_email_challenge(user) -> MFAChallenge:
    challenge = _new_challenge(user, MFAChallenge.METHOD_EMAIL, _new_pin())
    _send_pin_email(user, challenge.pin)
    return challenge


def resend_email_challenge(token: str) -> bool:
    """Schickt einen neuen Code zur laufenden Anmeldung (nach Bennu); der alte gilt nicht mehr.

    Fehlversuche zählen weiter, damit sich über „erneut senden“ keine zusätzlichen Rateversuche ergeben.
    False = Anmeldung abgelaufen oder gesperrt, bitte von vorn beginnen.
    """
    challenge = MFAChallenge.objects.select_related('user').filter(
        token=token, method=MFAChallenge.METHOD_EMAIL,
    ).first()
    if challenge is None or not challenge.is_valid() or not challenge.user.is_active:
        return False
    challenge.pin = _new_pin()
    challenge.expires_at = timezone.now() + timezone.timedelta(minutes=_EXPIRY)
    challenge.save(update_fields=['pin', 'expires_at'])
    _send_pin_email(challenge.user, challenge.pin)
    return True


def create_totp_challenge(user) -> MFAChallenge:
    return _new_challenge(user, MFAChallenge.METHOD_TOTP)


def _send_pin_email(user, pin: str) -> None:
    send_branded_mail(
        'Dein Anmeldecode für Ibis', 'emails/anmeldecode.html',
        {'user': user, 'code': pin, 'minuten': _EXPIRY}, [user.email],
    )


def verify_mfa_challenge(token: str, pin: str):
    """Verify token + PIN/TOTP. Returns the user on success, None on failure.

    Failed attempts are counted; after MAX_ATTEMPTS the challenge is invalidated
    so the user must request a new code (prevents brute-force).
    """
    try:
        challenge = MFAChallenge.objects.select_related('user').get(token=token)
    except MFAChallenge.DoesNotExist:
        return None

    if not challenge.is_valid():
        return None

    user = challenge.user
    correct = False

    if challenge.method == MFAChallenge.METHOD_EMAIL:
        correct = secrets.compare_digest(challenge.pin.encode(), pin.strip().encode())
    elif challenge.method == MFAChallenge.METHOD_TOTP:
        correct = _verify_totp(user, pin.strip())

    if not correct:
        challenge.failed_attempts += 1
        if challenge.failed_attempts >= MFAChallenge.MAX_ATTEMPTS:
            challenge.used = True  # lock out after MAX_ATTEMPTS wrong guesses
        challenge.save(update_fields=['failed_attempts', 'used'])
        return None

    challenge.used = True
    challenge.save(update_fields=['used'])
    return user


def _verify_totp(user, pin: str) -> bool:
    try:
        cfg = user.mfa_config
    except MFAConfig.DoesNotExist:
        return False
    if not cfg.totp_enabled or not cfg.totp_secret:
        return False
    return pyotp.TOTP(cfg.totp_secret).verify(pin, valid_window=1)


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def get_totp_uri(user, secret: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(
        name=user.email or user.username,
        issuer_name=_APP_NAME,
    )


def confirm_totp(user, secret: str, pin: str) -> bool:
    """Verify the PIN against the pending secret (before enabling TOTP)."""
    return pyotp.TOTP(secret).verify(pin, valid_window=1)
