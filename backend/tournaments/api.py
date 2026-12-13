"""Turniere: Anlegen/Bearbeiten mit Ausschreibungs-PDF und Vorbelegung (02a, 3.3; 02, Abschnitt 3).

Rechte (wie Vereine):
- Admin (is_staff): alle Turniere.
- Sportleiter: nur Turniere seiner Vereine (`Verein.mitarbeiter`).

Ablauf in der Maske: PDF wählen → `POST /tournaments/extract` liefert Vorschläge (nichts wird
gespeichert) → Sportleiter prüft → `POST /tournaments` → `PATCH /tournaments/{id}/announcement`.
"""
from types import SimpleNamespace

from django.db import transaction
from django.http import FileResponse
from ninja import File
from ninja.errors import HttpError
from ninja.files import UploadedFile
from ninja_extra import api_controller, route
from ninja_jwt.authentication import JWTAuth

from masterdata.models import CompetitionClass, sport_year_for
from vereinsverwaltung.models import Verein
from vereinsverwaltung.utils import is_sportleiter, sportleiter_verein_ids

from .extraction import extract_from_pdf
from .models import ClassTemplate, Tournament, TournamentAffiliation, TournamentClass, TournamentFee
from .schemas import (
    EDITABLE_STATUS,
    ClassTemplateSchema,
    CreateTournamentSchema,
    ExtractionSchema,
    TournamentListSchema,
    TournamentSchema,
    UpdateTournamentSchema,
    validate_tournament,
)

PDF_MAX_BYTES = 10 * 1024 * 1024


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
        'registration_deadline': t.registration_deadline,
        'location': t.location,
        'has_announcement': bool(t.announcement_pdf),
        'is_public': t.is_public,
        'status': t.status,
    }
    if full:
        d.update(
            announcement_filename=t.announcement_filename,
            extraction=t.extraction,
            forwarding_enabled=t.forwarding_enabled,
            forwarding_target=t.forwarding_target,
            allow_multiple_starts=t.allow_multiple_starts,
            requires_document=t.requires_document,
            document_hint=t.document_hint,
            fee_enabled=t.fee_enabled,
            fee_on_site=t.fee_on_site,
            affiliations=[a.name for a in t.affiliations.all()],
            fees=[
                {'class_group': f.class_group, 'affiliation': f.affiliation.name if f.affiliation else None,
                 'amount': f.amount}
                for f in t.fees.select_related('affiliation')
            ],
            excluded_class_ids=list(t.excluded_classes.values_list('id', flat=True)),
            custom_classes=[
                {**_class_fields(c), 'id': c.id, 'registration_count': c.registrations.count()}
                for c in t.custom_classes.prefetch_related('base_classes')
            ],
            registration_count=t.registrations.filter(status='AKTIV').count(),
            value1_label=t.value1_label,
            value1_type=t.value1_type,
            value2_enabled=t.value2_enabled,
            value2_label=t.value2_label,
            value2_type=t.value2_type,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
    return d


def _class_fields(c) -> dict:
    return {
        'name': c.name, 'base_class_ids': sorted(b.id for b in c.base_classes.all()),
        'distance_label': c.distance_label, 'face': c.face, 'peg': c.peg,
        'forwarding_allowed': c.forwarding_allowed,
    }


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


def _apply_fees(t: Tournament, affiliations: list[str] | None, fees: list | None) -> None:
    """Zugehörigkeiten (per Name, vorhandene bleiben erhalten) und Gebührentabelle (komplett ersetzt) speichern."""
    if affiliations is not None:
        names = [n.strip() for n in affiliations]
        if any(not n or len(n) > 60 for n in names):
            raise HttpError(400, 'Zugehörigkeiten brauchen eine Bezeichnung (höchstens 60 Zeichen).')
        if len({n.casefold() for n in names}) != len(names):
            raise HttpError(400, 'Jede Zugehörigkeit darf nur einmal vorkommen.')
        t.affiliations.exclude(name__in=names).delete()
        for i, name in enumerate(names):
            TournamentAffiliation.objects.update_or_create(tournament=t, name=name, defaults={'sort_order': i})
    if fees is not None:
        by_name = {a.name: a for a in t.affiliations.all()}
        seen = set()
        rows = []
        for f in fees:
            f = f if isinstance(f, dict) else f.model_dump()
            if f['class_group'] not in TournamentFee.ClassGroup.values:
                raise HttpError(400, 'Unbekannte Klassengruppe.')
            name = (f.get('affiliation') or '').strip() or None
            if name is not None and name not in by_name:
                raise HttpError(400, f'Unbekannte Zugehörigkeit „{name}“.')
            if name is None and by_name:
                raise HttpError(400, 'Bitte die Gebühr je Zugehörigkeit angeben.')
            key = (f['class_group'], name)
            if key in seen:
                raise HttpError(400, 'Doppelter Eintrag in der Gebührentabelle.')
            seen.add(key)
            rows.append(TournamentFee(tournament=t, class_group=f['class_group'],
                                      affiliation=by_name.get(name) if name else None, amount=f['amount']))
        t.fees.all().delete()
        TournamentFee.objects.bulk_create(rows)
    elif affiliations is not None:
        # Gebühren gelöschter Zugehörigkeiten sind per CASCADE weg; Einträge „ohne Zugehörigkeit“ passen nicht mehr
        if t.affiliations.exists():
            t.fees.filter(affiliation__isnull=True).delete()


def _class_ids(ids: list[int]) -> list[int]:
    ids = list(dict.fromkeys(ids))
    if CompetitionClass.objects.filter(pk__in=ids).count() != len(ids):
        raise HttpError(400, 'Unbekannte Wettkampfklasse.')
    return ids


def _apply_classes(t: Tournament, excluded: list[int] | None, customs: list | None) -> None:
    """Abgewählte WSV-Klassen und eigene Klassen speichern; eigene Klassen als Vorlage des Vereins merken."""
    if excluded is not None:
        t.excluded_classes.set(_class_ids(excluded))
    if customs is None:
        return
    customs = [c if isinstance(c, dict) else c.model_dump() for c in customs]
    for c in customs:
        for key in ('name', 'distance_label', 'face', 'peg'):
            c[key] = (c.get(key) or '').strip()
        c.setdefault('forwarding_allowed', False)  # beim PATCH fehlen nicht gesetzte Felder
        if not c['name']:
            raise HttpError(400, 'Eigene Klassen brauchen eine Bezeichnung.')
    if len({c['name'].casefold() for c in customs}) != len(customs):
        raise HttpError(400, 'Jede eigene Klasse darf nur einmal vorkommen.')
    existing = {c.id: c for c in t.custom_classes.all()}
    keep = {c['id'] for c in customs if c.get('id')}
    if keep - existing.keys():
        raise HttpError(400, 'Unbekannte eigene Klasse.')
    for cid, c in existing.items():
        if cid not in keep:
            if c.registrations.exists():
                raise HttpError(400, f'Die eigene Klasse „{c.name}“ hat Anmeldungen und kann nicht entfernt werden.')
            c.delete()
    # Namen erst freigeben, dann setzen (Umbenennen/Tauschen ohne Konflikt mit UNIQUE(tournament, name))
    for i, c in enumerate(customs):
        if c.get('id'):
            TournamentClass.objects.filter(pk=c['id']).update(name=f'~tmp~{c["id"]}')
    for i, c in enumerate(customs):
        base = _class_ids(c['base_class_ids'])
        if not base:
            raise HttpError(400, f'Für „{c["name"]}“ mindestens eine Basisklasse wählen.')
        fields = {k: c[k] for k in ('name', 'distance_label', 'face', 'peg', 'forwarding_allowed')}
        if c.get('id'):
            tc = existing[c['id']]
            for k, v in fields.items():
                setattr(tc, k, v)
            tc.sort_order = i
            tc.save()
        else:
            tc = TournamentClass.objects.create(tournament=t, sort_order=i, **fields)
        tc.base_classes.set(base)
        tpl, _ = ClassTemplate.objects.update_or_create(
            verein=t.verein, name=fields['name'], defaults={k: v for k, v in fields.items() if k != 'name'},
        )
        tpl.base_classes.set(base)


def _check_publishable(t: Tournament) -> None:
    if t.status != Tournament.Status.VEROEFFENTLICHT:
        return
    missing = t.missing_fees()
    if missing:
        raise HttpError(400, 'Zum Veröffentlichen fehlt die Gebühr für: ' + ', '.join(missing) + '.')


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

    # ── Vorlagen für eigene Klassen (je Verein) ──────────────────────────────

    @route.get('/class-templates', response=list[ClassTemplateSchema])
    def list_class_templates(self, request, verein_id: int):
        if not _can_view(request.user):
            raise HttpError(403, 'Forbidden')
        verein = _check_verein(request.user, verein_id)
        return [
            {**_class_fields(c), 'id': c.id, 'updated_at': c.updated_at}
            for c in verein.class_templates.prefetch_related('base_classes')
        ]

    @route.delete('/class-templates/{template_id}', response={204: None})
    def delete_class_template(self, request, template_id: int):
        if not (request.user.is_staff or request.user.has_perm('tournaments.change_tournament')):
            raise HttpError(403, 'Forbidden')
        tpl = ClassTemplate.objects.filter(pk=template_id).first()
        if tpl is None:
            raise HttpError(404, 'Vorlage nicht gefunden')
        _check_verein(request.user, tpl.verein_id)
        tpl.delete()
        return 204, None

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
        values = data.model_dump(exclude={'verein_id', 'affiliations', 'fees', 'excluded_class_ids', 'custom_classes'})
        values['document_hint'] = values['document_hint'].strip()
        values['date_to'] = values['date_to'] or values['date_from']
        values['sport_year'] = values['sport_year'] or sport_year_for(values['date_from'])
        values['value2_type'] = values['value2_type'] or ''
        if not values['value2_enabled']:
            values['value2_label'], values['value2_type'] = '', ''
        with transaction.atomic():
            t = Tournament.objects.create(verein=verein, created_by=request.user, **values)
            _apply_fees(t, data.affiliations, data.fees)
            _apply_classes(t, data.excluded_class_ids, data.custom_classes)
        return 201, _to_dict(t)

    @route.get('/{tournament_id}', response=TournamentSchema)
    def get_tournament(self, request, tournament_id: int):
        return _to_dict(_get_tournament(request.user, tournament_id, 'view'))

    @route.patch('/{tournament_id}', response=TournamentSchema)
    def update_tournament(self, request, tournament_id: int, data: UpdateTournamentSchema):
        t = _get_tournament(request.user, tournament_id, 'change')
        changes = data.model_dump(exclude_unset=True)
        affiliations = changes.pop('affiliations', None)
        fees = changes.pop('fees', None)
        excluded = changes.pop('excluded_class_ids', None)
        customs = changes.pop('custom_classes', None)
        for key in ('title', 'kind', 'competition_type', 'date_from', 'location', 'value1_label',
                    'value1_type', 'forwarding_enabled', 'allow_multiple_starts', 'is_public', 'value2_enabled',
                    'requires_document', 'fee_enabled', 'fee_on_site'):
            if key in changes and changes[key] is None:
                raise HttpError(400, f'Feld „{key}“ darf nicht leer sein.')
        if 'status' in changes and changes['status'] not in EDITABLE_STATUS:
            raise HttpError(400, 'Dieser Status kann hier nicht gesetzt werden.')
        if 'status' in changes and t.status == Tournament.Status.ERGEBNISSE_FREIGEGEBEN:
            raise HttpError(400, 'Die Ergebnisse sind freigegeben. Bitte zuerst die Freigabe zurücknehmen.')
        # Gespeicherte Werte hingen sonst in der Luft (Sekunden würden zu Punkten, Wert 2 verschwände)
        result_fields = {'value1_type', 'value2_type', 'value2_enabled'}
        changed = {k for k in result_fields & changes.keys() if (changes[k] or '') != (getattr(t, k) or '')}
        to_liga = changes.get('kind') == Tournament.Kind.LIGA and t.kind != Tournament.Kind.LIGA
        if (changed or to_liga) and t.registrations.filter(result__isnull=False).exists():
            raise HttpError(400, 'Es sind schon Ergebnisse erfasst. Turnierart „Liga“ und der Typ der Ergebniswerte '
                                 'lassen sich nicht mehr ändern.')
        if 'registration_deadline' in changes:
            if changes['registration_deadline'] is None:
                raise HttpError(400, 'Der Meldeschluss darf nicht leer sein.')
        if 'sport_year' in changes and changes['sport_year'] is None:
            changes['sport_year'] = sport_year_for(changes.get('date_from', t.date_from))
        if 'date_to' in changes and changes['date_to'] is None:
            changes['date_to'] = changes.get('date_from', t.date_from)
        for key in ('forwarding_target', 'value2_label', 'value2_type', 'document_hint'):
            if key in changes and changes[key] is None:
                changes[key] = ''

        merged = SimpleNamespace(**{**_to_dict(t), **changes})
        _validate_or_400(merged)

        old_deadline = t.registration_deadline
        with transaction.atomic():
            for key, value in changes.items():
                setattr(t, key, value.strip() if key == 'document_hint' else value)
            if t.registration_deadline != old_deadline and not t.deadline_passed():
                # Meldeschluss verschoben: Verarbeitung und Erinnerung laufen zum neuen Termin erneut
                t.deadline_processed_at = t.reminder_sent_at = None
            if not t.value2_enabled:
                t.value2_label, t.value2_type = '', ''
            t.save()
            _apply_fees(t, affiliations, fees)
            _apply_classes(t, excluded, customs)
            _check_publishable(t)
        return _to_dict(t)

    @route.delete('/{tournament_id}', response={204: None})
    def delete_tournament(self, request, tournament_id: int):
        t = _get_tournament(request.user, tournament_id, 'delete')
        if t.registrations.exists():
            raise HttpError(400, 'Zu diesem Turnier gibt es Anmeldungen. Bitte das Turnier absagen statt löschen.')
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
