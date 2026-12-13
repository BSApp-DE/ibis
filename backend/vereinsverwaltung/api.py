"""Vereinsverwaltung: Regionen, Vereine, Vereins-Benutzer und Einladungen (aus Bennu übernommen).

Rechte:
- Admin (is_staff): alles.
- Sportleiter: nur Vereine, denen er über `Verein.mitarbeiter` zugeordnet ist. Er pflegt die
  Vereinsdaten und das Logo und lädt weitere Sportleiter ein. Name/Kennung/Region ändert nur
  der Admin (Abweichung von Bennu: die Kennung hängt an der Region und soll stabil bleiben).
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from ninja import File
from ninja.errors import HttpError
from ninja.files import UploadedFile
from ninja_extra import api_controller, route
from ninja_jwt.authentication import JWTAuth

from backend.mail_utils import send_branded_mail

from .images import verify_raster_image
from .models import Region, Verein, VereinsEinladung
from .schemas import (
    CreateVereinSchema,
    EinladungResultSchema,
    EinladungSchema,
    PublicRegionSchema,
    RegionSchema,
    UpdateVereinSchema,
    VereinBenutzerSchema,
    VereinsEinladungSchema,
    VereinSchema,
)
from .utils import compute_volles_kuerzel_map, is_sportleiter, sportleiter_verein_ids

User = get_user_model()

SPORTLEITER = 'Sportleiter'
_LOGO_MAX_BYTES = 2 * 1024 * 1024
_LOGO_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}


def _leaf_ids(regions: list[Region]) -> set[int]:
    parent_ids = {r.region_uebergeordnet_id for r in regions if r.region_uebergeordnet_id}
    return {r.id for r in regions if r.id not in parent_ids}


def _region_to_dict(r: Region, volles_kuerzel: str) -> dict:
    return {
        'id': r.id,
        'region_name': r.region_name,
        'region_abbreviation': r.region_kuerzel,
        'region_full_abbreviation': volles_kuerzel,
        'region_type': r.region_typ,
        'region_parent_id': r.region_uebergeordnet_id,
    }


def _verein_to_dict(v: Verein) -> dict:
    return {
        'id': v.id,
        'name': v.name,
        'identifier': v.identifier,
        'region_id': v.region_id,
        'region_name': v.region.region_name,
        'region_full_abbreviation': v.region.get_volles_kuerzel(),
        'website': v.website,
        'description': v.description,
        'email': v.email,
        'founded': v.gegruendet,
        'logo_url': v.logo.url if v.logo else None,
    }


def _get_verein(verein_id: int) -> Verein:
    try:
        return Verein.objects.select_related('region').get(pk=verein_id)
    except Verein.DoesNotExist:
        raise HttpError(404, 'Verein nicht gefunden')


def _check_verein_zugriff(user, verein: Verein) -> None:
    """Staff darf alles; Sportleiter nur seine zugeordneten Vereine."""
    if user.is_staff:
        return
    if is_sportleiter(user) and verein.id in sportleiter_verein_ids(user):
        return
    raise HttpError(403, 'Forbidden')


def _get_leaf_region(region_id: int) -> Region:
    try:
        region = Region.objects.get(pk=region_id)
    except Region.DoesNotExist:
        raise HttpError(404, 'Region nicht gefunden')
    if Region.objects.filter(region_uebergeordnet=region).exists():
        raise HttpError(400, 'Vereine gehören immer zur untersten Region (diese Region hat Unterregionen).')
    return region


@api_controller('/regionen', tags=['Regionen'])
class RegionController:

    @route.get('', response=list[RegionSchema], auth=JWTAuth())
    def list_regionen(self, request, leaf_only: bool = False):
        if not (request.user.is_staff or request.user.has_perm('vereinsverwaltung.view_region')):
            raise HttpError(403, 'Forbidden')
        all_regions = list(Region.objects.all())
        kuerzel = compute_volles_kuerzel_map(all_regions)
        regions = all_regions
        if leaf_only:
            leaf = _leaf_ids(all_regions)
            regions = [r for r in all_regions if r.id in leaf]
        return [_region_to_dict(r, kuerzel[r.id]) for r in regions]


# Bewusst öffentlich (auth=None): Die Selbstregistrierung braucht die Regionsauswahl vor dem Login.
# Ausgegeben werden nur Name, Kürzel und Typ der Regionen — keine personenbezogenen Daten.
@api_controller('/public/regionen', tags=['Öffentlich'])
class PublicRegionController:

    @route.get('', response=list[PublicRegionSchema], auth=None)
    def list_public_regionen(self, request, leaf_only: bool = False):
        all_regions = list(Region.objects.all())
        kuerzel = compute_volles_kuerzel_map(all_regions)
        regions = all_regions
        if leaf_only:
            leaf = _leaf_ids(all_regions)
            regions = [r for r in all_regions if r.id in leaf]
        return [
            {
                'id': r.id,
                'name': r.region_name,
                'abbreviation': r.region_kuerzel,
                'full_abbreviation': kuerzel[r.id],
                'type': r.region_typ,
                'parent_id': r.region_uebergeordnet_id,
            }
            for r in regions
        ]


@api_controller('/vereine', tags=['Vereine'])
class VereinController:

    @route.get('', response=list[VereinSchema], auth=JWTAuth())
    def list_vereine(self, request):
        if not (request.user.is_staff or request.user.has_perm('vereinsverwaltung.view_verein')):
            raise HttpError(403, 'Forbidden')
        qs = Verein.objects.select_related('region').all()
        if not request.user.is_staff:
            # Sportleiter sehen nur ihre eigenen Vereine (IDOR-Schutz).
            qs = qs.filter(id__in=sportleiter_verein_ids(request.user))
        return [_verein_to_dict(v) for v in qs]

    @route.post('', response=VereinSchema, auth=JWTAuth())
    def create_verein(self, request, data: CreateVereinSchema):
        if not request.user.is_staff:
            raise HttpError(403, 'Forbidden')
        region = _get_leaf_region(data.region_id)
        if Verein.objects.filter(identifier=data.identifier).exists():
            raise HttpError(409, f'Die Vereinskennung „{data.identifier}“ ist bereits vergeben.')
        verein = Verein.objects.create(
            name=data.name,
            identifier=data.identifier,
            region=region,
            website=data.website,
            description=data.description,
            email=data.email,
            gegruendet=data.founded,
        )
        return _verein_to_dict(verein)

    @route.get('/{verein_id}', response=VereinSchema, auth=JWTAuth())
    def get_verein(self, request, verein_id: int):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        return _verein_to_dict(verein)

    @route.patch('/{verein_id}', response=VereinSchema, auth=JWTAuth())
    def update_verein(self, request, verein_id: int, data: UpdateVereinSchema):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        if not request.user.is_staff and (
            data.name is not None or data.identifier is not None or data.region_id is not None
        ):
            raise HttpError(403, 'Name, Kennung und Region des Vereins kann nur ein Admin ändern.')
        if data.name is not None:
            verein.name = data.name
        if data.identifier is not None:
            if Verein.objects.filter(identifier=data.identifier).exclude(pk=verein_id).exists():
                raise HttpError(409, f'Die Vereinskennung „{data.identifier}“ ist bereits vergeben.')
            verein.identifier = data.identifier
        if data.region_id is not None:
            verein.region = _get_leaf_region(data.region_id)
        if data.website is not None:
            verein.website = data.website
        if data.description is not None:
            verein.description = data.description
        if data.email is not None:
            verein.email = data.email
        if 'founded' in data.model_fields_set:
            verein.gegruendet = data.founded
        verein.save()
        return _verein_to_dict(verein)

    @route.delete('/{verein_id}', response={204: None}, auth=JWTAuth())
    def delete_verein(self, request, verein_id: int):
        if not request.user.is_staff:
            raise HttpError(403, 'Forbidden')
        verein = _get_verein(verein_id)
        if verein.tournaments.exists():
            raise HttpError(400, 'Der Verein hat noch Turniere und kann nicht gelöscht werden.')
        if verein.logo:
            verein.logo.delete(save=False)
        verein.delete()
        return 204, None

    # ── Logo ────────────────────────────────────────────────────────────────

    @route.patch('/{verein_id}/logo', response=VereinSchema, auth=JWTAuth())
    def upload_logo(self, request, verein_id: int, logo: UploadedFile = File(...)):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        if logo.content_type not in _LOGO_CONTENT_TYPES:
            raise HttpError(400, 'Ungültiges Dateiformat. Erlaubt: JPG, PNG, WebP, GIF')
        if logo.size > _LOGO_MAX_BYTES:
            raise HttpError(400, 'Logo darf maximal 2 MB groß sein')
        logo = verify_raster_image(logo)
        if verein.logo:
            verein.logo.delete(save=False)
        verein.logo = logo
        verein.save(update_fields=['logo'])
        return _verein_to_dict(verein)

    @route.delete('/{verein_id}/logo', response={204: None}, auth=JWTAuth())
    def delete_logo(self, request, verein_id: int):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        if verein.logo:
            verein.logo.delete(save=False)
            verein.logo = None
            verein.save(update_fields=['logo'])
        return 204, None

    # ── Benutzer des Vereins (Sportleiter) ──────────────────────────────────

    @route.get('/{verein_id}/benutzer', response=list[VereinBenutzerSchema], auth=JWTAuth())
    def list_verein_benutzer(self, request, verein_id: int):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        return [
            {'id': u.id, 'username': u.username, 'email': u.email,
             'groups': list(u.groups.values_list('name', flat=True))}
            for u in verein.mitarbeiter.prefetch_related('groups').order_by('username')
        ]

    @route.post('/{verein_id}/benutzer/{user_id}', response={204: None}, auth=JWTAuth())
    def add_verein_benutzer(self, request, verein_id: int, user_id: int):
        # Nur Admin: Sportleiter fügen Benutzer ausschließlich per Einladung hinzu.
        if not request.user.is_staff:
            raise HttpError(403, 'Forbidden')
        verein = _get_verein(verein_id)
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            raise HttpError(404, 'Benutzer nicht gefunden')
        verein.mitarbeiter.add(user)
        return 204, None

    @route.delete('/{verein_id}/benutzer/{user_id}', response={204: None}, auth=JWTAuth())
    def remove_verein_benutzer(self, request, verein_id: int, user_id: int):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        if not request.user.is_staff and user_id == request.user.id:
            raise HttpError(400, 'Du kannst Dich nicht selbst aus dem Verein entfernen.')
        verein.mitarbeiter.remove(*verein.mitarbeiter.filter(pk=user_id))
        return 204, None

    # ── Einladungen ─────────────────────────────────────────────────────────

    @route.post('/{verein_id}/einladen', response=EinladungResultSchema, auth=JWTAuth())
    def einladen(self, request, verein_id: int, data: EinladungSchema):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        if data.role != SPORTLEITER:
            raise HttpError(400, 'Rolle muss Sportleiter sein')

        email = data.email.strip().lower()
        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user:
            with transaction.atomic():
                verein.mitarbeiter.add(existing_user)
                gruppe, _ = Group.objects.get_or_create(name=SPORTLEITER)
                existing_user.groups.add(gruppe)
            return {
                'status': 'zugeordnet',
                'message': f'Der Benutzer mit dieser E-Mail-Adresse wurde dem Verein zugeordnet und '
                           f'erhält die Rolle {SPORTLEITER}.',
            }

        # Alte Einladung löschen statt update_or_create: Token und erstellt_am werden nur bei
        # create() neu gesetzt — sonst würde ein ggf. abgelaufener Token erneut verschickt.
        VereinsEinladung.objects.filter(verein=verein, email=email).delete()
        einladung = VereinsEinladung.objects.create(
            verein=verein, email=email, rolle=SPORTLEITER, eingeladen_von=request.user,
        )
        send_branded_mail(
            subject=f'Einladung zu {verein.name}',
            template_name='emails/einladung.html',
            context={
                'club_name': verein.name,
                'role': SPORTLEITER,
                'token': einladung.token,
                'ablauf_tage': VereinsEinladung.ABLAUF_TAGE,
            },
            recipient_list=[email],
        )
        return {'status': 'eingeladen', 'message': f'Eine Einladungs-E-Mail wurde an {email} gesendet.'}

    @route.get('/{verein_id}/einladungen', response=list[VereinsEinladungSchema], auth=JWTAuth())
    def list_verein_einladungen(self, request, verein_id: int):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        return [
            {'id': e.id, 'email': e.email, 'role': e.rolle, 'created_at': e.erstellt_am}
            for e in verein.einladungen.order_by('-erstellt_am')
        ]

    @route.delete('/{verein_id}/einladungen/{einladung_id}', response={204: None}, auth=JWTAuth())
    def widerrufe_einladung(self, request, verein_id: int, einladung_id: int):
        verein = _get_verein(verein_id)
        _check_verein_zugriff(request.user, verein)
        deleted, _ = VereinsEinladung.objects.filter(pk=einladung_id, verein=verein).delete()
        if not deleted:
            raise HttpError(404, 'Einladung nicht gefunden')
        return 204, None
