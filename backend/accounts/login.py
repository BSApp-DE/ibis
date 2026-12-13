"""Erster Anmeldeschritt, gemeinsam für API und Django-Admin: Passwort prüfen, Fehlversuche begrenzen (nach Bennu)."""
from django.contrib.auth import authenticate, get_user_model

from backend.request_utils import get_client_ip, rate_limit_exceeded, rate_limit_record

LOGIN_FAIL_LIMIT = 10
LOGIN_FAIL_WINDOW = 900  # 15 Minuten
LOGIN_BLOCKED_MESSAGE = 'Zu viele Anmeldeversuche. Bitte in 15 Minuten erneut versuchen.'


def _key(request) -> str:
    return f'login_fail:{get_client_ip(request)}'


def login_blocked(request) -> bool:
    return rate_limit_exceeded(_key(request), LOGIN_FAIL_LIMIT)


def check_credentials(request, username: str, password: str):
    """Aktiver Benutzer oder None. Groß- und Kleinschreibung des Benutzernamens ist egal."""
    username = username.strip()
    # Ohne Treffer die Eingabe durchreichen: `authenticate` gleicht dann die Antwortzeit an
    stored = get_user_model().objects.filter(username__iexact=username).values_list('username', flat=True).first()
    user = authenticate(request, username=stored or username, password=password)
    if user is None or not user.is_active:
        rate_limit_record(_key(request), LOGIN_FAIL_WINDOW)
        return None
    return user
