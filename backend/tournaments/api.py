"""Turniere: Anlegen/Bearbeiten mit Ausschreibungs-PDF und Vorbelegung (02a, 3.3; 02, Abschnitt 3).

Rechte (wie Vereine):
- Admin (is_staff): alle Turniere.
- Sportleiter: nur Turniere seiner Vereine (`Verein.mitarbeiter`).

Ablauf in der Maske: PDF wählen → `POST /tournaments/extract` liefert Vorschläge (nichts wird
gespeichert) → Sportleiter prüft → `POST /tournaments` → `PATCH /tournaments/{id}/announcement`.
"""
import datetime
from types import SimpleNamespace

from django.http import FileResponse
from django.utils import timezone
from ninja import File
from ninja.errors import HttpError
from ninja.files import UploadedFile
from ninja_extra import api_controller, route
from ninja_jwt.authentication import JWTAuth

from masterdata.models import sport_year_for
from vereinsverwaltung.models import Verein
from vereinsverwaltung.utils import is_sportleiter, sportleiter_verein_ids

from .extraction import extract_from_pdf
from .models import Tournament
from .schemas import (
    EDITABLE_STATUS,
    CreateTournamentSchema,
    ExtractionSchema,
    TournamentListSchema,
    TournamentSchema,
    UpdateTournamentSchema,
    validate_tournament,
)

PDF_MAX_BYTES = 10 * 1024 * 1024


def _local(dt: datetime.datetime) -> datetime.datetime:
    """Eingabe ohne Zeitzone = Ortszeit; Ausgabe immer in Ortszeit."""
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt)
    return timezone.localtime(dt)


def _to_dict(t: Tournament, full: bool = True) -> dict:
    d = {
        'id': t.id,
        'verein_id': t.verein_id,
        'verein_name': t.verein.name,
        'title': t.title,
        'kind': t.kind,
        'competition_type': t.competition_type,
        'date_from': t.date_from,
        'date_to': t.date_to,
        'sport_year': t.sport_year,
        'registration_deadline': timezone.localtime(t.registration_deadline),
        'location': t.location,
        'has_announcement': bool(t.announcement_pdf),
        'status': t.status,
    }
    if full:
        d.update(
            announcement_filename=t.announcement_filename,
            extraction=t.extraction,
            forwarding_enabled=t.forwarding_enabled,
            forwarding_target=t.forwarding_target,
            allow_multiple_starts=t.allow_multiple_starts,
            value1_label=t.value1_label,
            value1_type=t.value1_type,
            value2_enabled=t.value2_enabled,
            value2_label=t.value2_label,
            value2_type=t.value2_type,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
    return d


def _can_view(user) -> bool:
    return user.is_staff or user.has_perm('tournaments.view_tournament')


def _check_verein(user, verein_id: int) -> Verein:
    try:
        verein = Verein.objects.get(pk=verein_id)
    except Verein.DoesNotExist:
        raise HttpError(404, 'Verein nicht gefunden')
    if user.is_staff:
        return verein
    if is_sportleiter(user) and verein.id in sportleiter_verein_ids(user):
        return verein
    raise HttpError(403, 'Forbidden')


def _get_tournament(user, tournament_id: int, perm: str) -> Tournament:
    if not (user.is_staff or user.has_perm(f'tournaments.{perm}_tournament')):
        raise HttpError(403, 'Forbidden')
    try:
        t = Tournament.objects.select_related('verein').get(pk=tournament_id)
    except Tournament.DoesNotExist:
        raise HttpError(404, 'Turnier nicht gefunden')
    _check_verein(user, t.verein_id)
    return t


def _validate_or_400(t) -> None:
    try:
        validate_tournament(t)
    except ValueError as e:
        raise HttpError(400, str(e))


def _read_pdf(upload: UploadedFile) -> UploadedFile:
    """Nur echte PDFs bis 10 MB (Content-Type des Clients ist frei wählbar → Signatur prüfen)."""
    if upload.size > PDF_MAX_BYTES:
        raise HttpError(400, 'Die PDF-Datei darf maximal 10 MB groß sein.')
    head = upload.read(5)
    upload.seek(0)
    if head != b'%PDF-':
        raise HttpError(400, 'Die Datei ist kein PDF.')
    return upload


def _extract(upload: UploadedFile):
    try:
        result = extract_from_pdf(upload.file, filename=upload.name)
    except Exception:
        raise HttpError(400, 'Die PDF-Datei konnte nicht gelesen werden.')
    finally:
        upload.seek(0)
    return result


@api_controller('/tournaments', tags=['Turniere'], auth=JWTAuth())
class TournamentController:

    @route.get('', response=list[TournamentListSchema])
    def list_tournaments(self, request):
        if not _can_view(request.user):
            raise HttpError(403, 'Forbidden')
        qs = Tournament.objects.select_related('verein')
        if not request.user.is_staff:
            qs = qs.filter(verein_id__in=sportleiter_verein_ids(request.user))
        return [_to_dict(t, full=False) for t in qs]

    @route.post('/extract', response=ExtractionSchema)
    def extract(self, request, pdf: UploadedFile = File(...)):
        """Liest Turnierdaten aus einer Ausschreibung. Speichert nichts."""
        if not (request.user.is_staff or request.user.has_perm('tournaments.add_tournament')):
            raise HttpError(403, 'Forbidden')
        return _extract(_read_pdf(pdf)).to_json()

    @route.post('', response={201: TournamentSchema})
    def create_tournament(self, request, data: CreateTournamentSchema):
        if not (request.user.is_staff or request.user.has_perm('tournaments.add_tournament')):
            raise HttpError(403, 'Forbidden')
        verein = _check_verein(request.user, data.verein_id)
        _validate_or_400(data)
        values = data.model_dump(exclude={'verein_id'})
        values['date_to'] = values['date_to'] or values['date_from']
        values['sport_year'] = values['sport_year'] or sport_year_for(values['date_from'])
        values['registration_deadline'] = _local(values['registration_deadline'])
        values['value2_type'] = values['value2_type'] or ''
        if not values['value2_enabled']:
            values['value2_label'], values['value2_type'] = '', ''
        t = Tournament.objects.create(verein=verein, created_by=request.user, **values)
        return 201, _to_dict(t)

    @route.get('/{tournament_id}', response=TournamentSchema)
    def get_tournament(self, request, tournament_id: int):
        return _to_dict(_get_tournament(request.user, tournament_id, 'view'))

    @route.patch('/{tournament_id}', response=TournamentSchema)
    def update_tournament(self, request, tournament_id: int, data: UpdateTournamentSchema):
        t = _get_tournament(request.user, tournament_id, 'change')
        changes = data.model_dump(exclude_unset=True)
        for key in ('title', 'kind', 'competition_type', 'date_from', 'location', 'value1_label',
                    'value1_type', 'forwarding_enabled', 'allow_multiple_starts', 'value2_enabled'):
            if key in changes and changes[key] is None:
                raise HttpError(400, f'Feld „{key}“ darf nicht leer sein.')
        if 'status' in changes and changes['status'] not in EDITABLE_STATUS:
            raise HttpError(400, 'Dieser Status kann hier nicht gesetzt werden.')
        if 'registration_deadline' in changes:
            if changes['registration_deadline'] is None:
                raise HttpError(400, 'Der Meldeschluss darf nicht leer sein.')
            changes['registration_deadline'] = _local(changes['registration_deadline'])
        if 'sport_year' in changes and changes['sport_year'] is None:
            changes['sport_year'] = sport_year_for(changes.get('date_from', t.date_from))
        if 'date_to' in changes and changes['date_to'] is None:
            changes['date_to'] = changes.get('date_from', t.date_from)
        for key in ('forwarding_target', 'value2_label', 'value2_type'):
            if key in changes and changes[key] is None:
                changes[key] = ''

        merged = SimpleNamespace(**{**_to_dict(t), **changes})
        merged.registration_deadline = _local(merged.registration_deadline)
        _validate_or_400(merged)

        for key, value in changes.items():
            setattr(t, key, value)
        if not t.value2_enabled:
            t.value2_label, t.value2_type = '', ''
        t.save()
        return _to_dict(t)

    @route.delete('/{tournament_id}', response={204: None})
    def delete_tournament(self, request, tournament_id: int):
        t = _get_tournament(request.user, tournament_id, 'delete')
        t.delete_announcement()
        t.delete()
        return 204, None

    # ── Ausschreibung (PDF) ─────────────────────────────────────────────────

    @route.patch('/{tournament_id}/announcement', response=TournamentSchema)
    def upload_announcement(self, request, tournament_id: int, pdf: UploadedFile = File(...)):
        t = _get_tournament(request.user, tournament_id, 'change')
        _read_pdf(pdf)
        extraction = _extract(pdf).to_json()
        t.delete_announcement()
        t.announcement_pdf = pdf
        t.announcement_filename = (pdf.name or 'ausschreibung.pdf')[:255]
        t.extraction = extraction
        t.save()
        return _to_dict(t)

    @route.delete('/{tournament_id}/announcement', response={204: None})
    def delete_announcement(self, request, tournament_id: int):
        t = _get_tournament(request.user, tournament_id, 'change')
        t.delete_announcement()
        t.save()
        return 204, None

    @route.get('/{tournament_id}/announcement')
    def download_announcement(self, request, tournament_id: int):
        """Liefert das PDF zur Anzeige im Browser (inline). Das Frontend lädt es per Fetch mit Token
        und zeigt es als Blob-URL an; Einbettung per <iframe> auf die API-URL ist nicht nötig."""
        t = _get_tournament(request.user, tournament_id, 'view')
        if not t.announcement_pdf:
            raise HttpError(404, 'Keine Ausschreibung hochgeladen')
        try:
            fh = t.announcement_pdf.open('rb')
        except FileNotFoundError:
            raise HttpError(404, 'Keine Ausschreibung hochgeladen')
        return FileResponse(
            fh,
            content_type='application/pdf',
            as_attachment=False,
            filename=t.announcement_filename or 'ausschreibung.pdf',
        )
