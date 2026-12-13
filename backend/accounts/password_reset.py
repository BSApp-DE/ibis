"""„Passwort vergessen“: Link per E-Mail, neues Passwort setzen, alle Sitzungen beenden.

Das Token kommt aus Djangos `default_token_generator`: nicht gespeichert, `PASSWORD_RESET_TIMEOUT` gültig und nach der
Passwortänderung (oder einer neuen Anmeldung bzw. geänderter E-Mail) wertlos. Der zweite Faktor bleibt unangetastet:
Nach dem Zurücksetzen folgt der normale Login mit Code.
"""
import logging
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.db.models import Q
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from ninja_jwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from backend.mail_utils import send_branded_mail

from .models import MFAChallenge

log = logging.getLogger(__name__)
User = get_user_model()


def send_reset_links(identifier: str) -> None:
    """Schickt allen passenden aktiven Konten einen Link. Gibt nie zurück, ob es ein Konto gibt."""
    users = User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier), is_active=True)
    for user in users[:5]:
        if not user.email:
            continue
        query = urlencode({
            'uid': urlsafe_base64_encode(force_bytes(user.pk)), 'token': default_token_generator.make_token(user),
        })
        try:
            send_branded_mail(
                'Neues Passwort für Ibis', 'emails/passwort_vergessen.html',
                {'user': user, 'link': f'{settings.FRONTEND_URL}/passwort-neu?{query}',
                 'minuten': settings.PASSWORD_RESET_TIMEOUT // 60},
                [user.email],
            )
        except Exception:  # Ein Fehler hier darf nicht verraten, dass es das Konto gibt
            log.exception('Mail zum Zurücksetzen des Passworts fehlgeschlagen (Benutzer %s)', user.pk)


def user_for_token(uid: str, token: str):
    """Aktiver Benutzer zu einem gültigen Link, gesperrt bis zum Ende der Transaktion; sonst None."""
    try:
        pk = int(force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError):
        return None
    user = User.objects.select_for_update().filter(pk=pk, is_active=True).first()
    return user if user and default_token_generator.check_token(user, token) else None


def end_sessions(user) -> None:
    """Sperrt alle Refresh-Tokens und offenen Login-Codes. Laufende Access-Tokens gelten noch höchstens 15 Minuten."""
    tokens = OutstandingToken.objects.filter(user=user, expires_at__gt=timezone.now(), blacklistedtoken__isnull=True)
    BlacklistedToken.objects.bulk_create([BlacklistedToken(token=t) for t in tokens], ignore_conflicts=True)
    MFAChallenge.objects.filter(user=user, used=False).update(used=True)


def send_changed_notice(user) -> None:
    if not user.email:
        return
    try:
        send_branded_mail('Dein Passwort wurde geändert', 'emails/passwort_geaendert.html', {'user': user}, [user.email])
    except Exception:  # Das Passwort ist schon geändert
        log.exception('Hinweis auf geändertes Passwort fehlgeschlagen (Benutzer %s)', user.pk)
