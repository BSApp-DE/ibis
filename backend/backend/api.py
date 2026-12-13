from django.conf import settings
from django.contrib.auth import get_user_model
from ninja import Schema
from ninja.errors import HttpError
from ninja_extra import NinjaExtraAPI
from ninja_jwt.settings import api_settings
from ninja_jwt.token_blacklist.models import OutstandingToken
from ninja_jwt.tokens import RefreshToken
from ninja_jwt.utils import datetime_from_epoch

from accounts.api import AuthController
from masterdata.api import MasterdataController
from registrations.api import (
    PublicTournamentController,
    RegistrantController,
    TournamentRegistrationController,
)
from registrations.mail_texts_api import TournamentMailTextController, VereinMailTextController
from results.api import PublicResultController, ResultController
from tournaments.api import TournamentController
from user_management.api import GroupController, PermissionController, UserController
from vereinsverwaltung.api import PublicRegionController, RegionController, VereinController

api = NinjaExtraAPI(
    title='Ibis API',
    version='1.0.0',
    description='Ibis – Bogenturniere: Ausschreibung, Anmeldung, Ergebnisse',
)

api.register_controllers(AuthController)
api.register_controllers(UserController)
api.register_controllers(GroupController)
api.register_controllers(PermissionController)
api.register_controllers(RegionController)
api.register_controllers(PublicRegionController)
api.register_controllers(VereinController)
api.register_controllers(TournamentController)
api.register_controllers(MasterdataController)
api.register_controllers(TournamentRegistrationController)
api.register_controllers(PublicTournamentController)
api.register_controllers(RegistrantController)
api.register_controllers(VereinMailTextController)
api.register_controllers(TournamentMailTextController)
api.register_controllers(ResultController)
api.register_controllers(PublicResultController)


class _RefreshIn(Schema):
    refresh: str


class _TokenPair(Schema):
    access: str
    refresh: str


@api.post('/token/refresh', auth=None, response=_TokenPair, tags=['Auth'])
def token_refresh(request, data: _RefreshIn):
    try:
        old_token = RefreshToken(data.refresh)
        access = str(old_token.access_token)
        # Rotate: mint a new refresh token with a new JTI
        old_token.set_jti()
        old_token.set_exp()
        try:
            old_token.set_iat()
        except AttributeError:
            pass
        new_refresh = str(old_token)
        # Erneuerte Tokens dem Benutzer zuordnen, damit „Passwort vergessen“ alle Sitzungen beenden kann
        user = get_user_model().objects.get(pk=old_token[api_settings.USER_ID_CLAIM])
        OutstandingToken.objects.create(
            user=user, jti=old_token[api_settings.JTI_CLAIM], token=new_refresh,
            created_at=old_token.current_time, expires_at=datetime_from_epoch(old_token['exp']),
        )
        # Blacklist the original token so a stolen copy cannot be reused
        try:
            RefreshToken(data.refresh).blacklist()
        except Exception:
            pass
        return {'access': access, 'refresh': new_refresh}
    except Exception:
        raise HttpError(401, 'Token invalid or expired')


@api.get('/config', auth=None, tags=['Config'])
def get_config(request):
    return {'allow_registration': getattr(settings, 'ALLOW_REGISTRATION', False)}
