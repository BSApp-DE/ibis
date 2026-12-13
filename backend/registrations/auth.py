"""Melder-Token (02, Abschnitt 2a): eigener JWT-Typ mit `scope=registrant`.

Signiert mit einem vom SECRET_KEY abgeleiteten, eigenen Schlüssel. Die Sportleiter-Endpunkte (`JWTAuth`)
akzeptieren dieses Token nicht, und umgekehrt akzeptiert `RegistrantAuth` keine Sportleiter-Tokens.
"""
import hashlib
from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone
from ninja.security import HttpBearer

from .models import Registrant

TOKEN_LIFETIME = timedelta(hours=12)
_ALGORITHM = 'HS256'
_AUDIENCE = 'ibis-registrant'


def _key() -> str:
    return hashlib.sha256(f'{settings.SECRET_KEY}:registrant'.encode()).hexdigest()


def issue_token(registrant: Registrant) -> tuple[str, int]:
    exp = timezone.now() + TOKEN_LIFETIME
    payload = {
        'scope': 'registrant', 'rid': registrant.id, 'email': registrant.email,
        'aud': _AUDIENCE, 'exp': exp,
    }
    return jwt.encode(payload, _key(), algorithm=_ALGORITHM), int(exp.timestamp())


class RegistrantAuth(HttpBearer):
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(token, _key(), algorithms=[_ALGORITHM], audience=_AUDIENCE)
        except jwt.PyJWTError:
            return None
        if payload.get('scope') != 'registrant':
            return None
        registrant = Registrant.objects.filter(pk=payload.get('rid'), email=payload.get('email')).first()
        if registrant is None:
            return None
        request.registrant = registrant
        return registrant
