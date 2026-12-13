"""Anmeldung von Teilnehmern (01, 3.3; 02, Abschnitt 2a; 02a, 3.4).

- `PublicTournamentController` (`/public/tournaments`, ohne Login): veröffentlichte Turniere + Ausschreibung.
- `RegistrantController` (`/registrant`): Melder-Login per E-Mail-Link, „Meine Schützen“, Anmeldungen.
- `TournamentRegistrationController` (`/tournaments/{id}/registrations`, Sportleiter): Teilnehmerliste,
  Excel-Export, Nachmeldung, Storno, Prüfung der Eingangsvoraussetzungen.
"""
import datetime
import re
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from ninja import File
from ninja.errors import HttpError
from ninja.files import UploadedFile
from ninja_extra import api_controller, route
from ninja_jwt.authentication import JWTAuth

from backend.mail_utils import send_branded_mail
from backend.request_utils import get_client_ip, rate_limit_exceeded, rate_limit_record
from masterdata.models import (
    Discipline,
    determine_class,
)
from tournaments.api import _get_tournament
from tournaments.models import Tournament, setup_for

from . import workflow
from .auth import RegistrantAuth, issue_token
from .documents import content_type_of, normalize_document
from .exports import XLSX_CONTENT_TYPE, participants_xlsx
from .models import Archer, ArcherContact, MagicLinkToken, Registrant, Registration
from .schemas import (
    ArcherInSchema,
    ArcherSchema,
    ArcherUpdateSchema,
    ClassPreviewSchema,
    CreateRegistrationSchema,
    EntrySchema,
    LoginRequestSchema,
    MessageSchema,
    ParticipantSchema,
    PublicTournamentSchema,
    RegistrantSchema,
    RegistrantTokenSchema,
    RegistrationSchema,
    RejectDocumentSchema,
    VerifySchema,
)
from .services import check_person, check_promotion, clean_archer_input, create_start, participant_entries

LOGIN_LIMIT_PER_IP = 10
LOGIN_LIMIT_PER_EMAIL = 5
LOGIN_WINDOW = 3600
NEXT_RE = re.compile(r'^/(?:turniere/\d+/anmelden|melder)$')


def safe_next(value: str | None) -> str:
    """Nur interne, bekannte Ziele (kein Open Redirect)."""
    return value if value and NEXT_RE.match(value) else '/melder'


LOGIN_MESSAGE = 'Falls die Adresse gültig ist, wurde ein Anmeldelink verschickt. Bitte prüfe dein Postfach.'


def _check_not_released(t: Tournament) -> None:
    """Nach der Freigabe steht die Ergebnisliste fest: kein Storno, bis die Freigabe zurückgenommen ist."""
    if t.status == Tournament.Status.ERGEBNISSE_FREIGEGEBEN:
        raise HttpError(400, 'Die Ergebnisse sind freigegeben, ein Storno ist nicht mehr möglich.')


# ── Turniere (öffentlich) ────────────────────────────────────────────────────

def registration_open(t: Tournament) -> bool:
    return t.status == Tournament.Status.VEROEFFENTLICHT and not t.deadline_passed()


def _public_dict(t: Tournament) -> dict:
    return {
        'id': t.id, 'verein_name': t.verein.name, 'title': t.title, 'kind': t.kind,
        'competition_type': t.competition_type, 'date_from': t.date_from, 'date_to': t.date_to,
        'sport_year': t.sport_year, 'registration_deadline': t.registration_deadline,
        'location': t.location, 'has_announcement': bool(t.announcement_pdf),
        'registration_open': registration_open(t), 'has_results': t.status == Tournament.Status.ERGEBNISSE_FREIGEGEBEN,
        'forwarding_enabled': t.forwarding_enabled,
        'forwarding_target': t.forwarding_target, 'allow_multiple_starts': t.allow_multiple_starts,
        'requires_document': t.requires_document, 'document_hint': t.document_hint,
        'fee_enabled': t.fee_enabled, 'fee_on_site': t.fee_on_site,
        'affiliations': [{'id': a.id, 'name': a.name} for a in t.affiliations.all()],
        'fees': [
            {'class_group': fe.class_group, 'affiliation_id': fe.affiliation_id, 'amount': fe.amount}
            for fe in t.fees.all()
        ],
    }


def _published(tournament_id: int) -> Tournament:
    t = Tournament.objects.select_related('verein').filter(
        pk=tournament_id, status=Tournament.Status.VEROEFFENTLICHT,
    ).first()
    if t is None:
        raise HttpError(404, 'Turnier nicht gefunden')
    return t


@api_controller('/public/tournaments', tags=['Anmeldung'], auth=None)
class PublicTournamentController:

    @route.get('', response=list[PublicTournamentSchema])
    def list_tournaments(self, request, date_from: datetime.date | None = None, date_to: datetime.date | None = None):
        """Öffentliche, veröffentlichte Turniere. Ohne Zeitraum: die noch nicht vorbei sind; mit Zeitraum
        (Kalender): alle, die ihn berühren (höchstens ein Jahr). Nicht öffentliche Turniere sind nur über den Link erreichbar."""
        qs = Tournament.objects.select_related('verein').filter(
            status__in=(Tournament.Status.VEROEFFENTLICHT, Tournament.Status.ERGEBNISSE_FREIGEGEBEN), is_public=True,
        ).order_by('date_from', 'title')
        if date_from is None and date_to is None:
            qs = qs.filter(date_to__gte=timezone.localdate())
        else:
            if date_from is None or date_to is None or not 0 <= (date_to - date_from).days <= 400:
                raise HttpError(400, 'Ungültiger Zeitraum.')
            qs = qs.filter(date_to__gte=date_from, date_from__lte=date_to)
        return [_public_dict(t) for t in qs]

    @route.get('/{tournament_id}', response=PublicTournamentSchema)
    def get_tournament(self, request, tournament_id: int):
        return _public_dict(_published(tournament_id))

    @route.get('/{tournament_id}/announcement')
    def announcement(self, request, tournament_id: int):
        t = _published(tournament_id)
        if not t.announcement_pdf:
            raise HttpError(404, 'Keine Ausschreibung hochgeladen')
        try:
            fh = t.announcement_pdf.open('rb')
        except FileNotFoundError:
            raise HttpError(404, 'Keine Ausschreibung hochgeladen')
        return FileResponse(fh, content_type='application/pdf', as_attachment=False,
                            filename=t.announcement_filename or 'ausschreibung.pdf')


# ── Melder ───────────────────────────────────────────────────────────────────

def _contact_dict(c: ArcherContact) -> dict:
    a = c.archer
    return {
        'id': c.id, 'archer_id': a.id, 'federation_id': a.federation_id, 'federation_code': a.federation.code,
        'member_no': a.member_no, 'last_name': c.last_name, 'first_name': c.first_name,
        'birth_year': c.birth_year, 'gender': c.gender, 'club_name': c.club_name,
        'promotion_target': a.promotion_target,
    }


def _registration_dict(r: Registration) -> dict:
    t = r.tournament
    released = t.status == Tournament.Status.ERGEBNISSE_FREIGEGEBEN
    return {
        'id': r.id, 'tournament_id': t.id, 'tournament_title': t.title, 'tournament_date_from': t.date_from,
        'tournament_location': t.location, 'registration_deadline': t.registration_deadline,
        'last_name': r.snapshot_last_name, 'first_name': r.snapshot_first_name,
        'birth_year': r.snapshot_birth_year, 'gender': r.snapshot_gender, 'club_name': r.snapshot_club_name,
        'discipline_name': r.discipline.name, 'competition_class_number': r.competition_class.number,
        'competition_class_name': r.competition_class.name, 'is_promoted': r.is_promoted,
        'custom_class_name': r.custom_class.name if r.custom_class else None,
        'forwarding_requested': r.forwarding_requested, 'status': r.status, 'created_at': r.created_at,
        'cancelled_at': r.cancelled_at,
        'can_cancel': r.status == Registration.Status.AKTIV and not t.deadline_passed() and not released,
        'has_results': released,
        **_requirement_fields(r),
        'can_upload': r.status == Registration.Status.AKTIV and r.document_required and not t.deadline_passed(),
    }


def _requirement_fields(r: Registration) -> dict:
    """Stand der Eingangsvoraussetzungen, gleich für Melder und Sportleiter."""
    t = r.tournament
    return {
        'reference': r.reference,
        'confirmed_at': r.confirmed_at,
        'rejection_reason': r.rejection_reason,
        'open_items': workflow.open_items(r) if r.status == Registration.Status.AKTIV else [],
        'requires_document': r.document_required,
        'requires_fee': t.requires_fee,
        'requires_payment': r.payment_required,
        'fee_on_site': t.fee_enabled and t.fee_on_site,
        'fee_amount': r.fee_amount,
        'affiliation_name': r.affiliation_name,
        'payment_purpose': r.payment_purpose if r.payment_required else '',
        'payment_confirmed_at': r.payment_confirmed_at,
        'has_document': bool(r.document),
        'document_filename': r.document_filename,
        'document_content_type': content_type_of(r.document.name) if r.document else '',
        'document_status': r.document_status,
        'document_reject_reason': r.document_reject_reason,
    }


def _serve_document(r: Registration):
    if not r.document:
        raise HttpError(404, 'Kein Dokument hochgeladen')
    try:
        fh = r.document.open('rb')
    except FileNotFoundError:
        raise HttpError(404, 'Kein Dokument hochgeladen')
    return FileResponse(fh, content_type=content_type_of(r.document.name), as_attachment=False,
                        filename=r.document_filename or r.document.name.rsplit('/', 1)[-1])


def _get_contact(registrant: Registrant, contact_id: int) -> ArcherContact:
    c = ArcherContact.objects.select_related('archer__federation').filter(
        pk=contact_id, registrant=registrant,
    ).first()
    if c is None:
        raise HttpError(404, 'Schütze nicht gefunden')
    return c


def _discipline(discipline_id: int) -> Discipline:
    d = Discipline.objects.filter(pk=discipline_id).first()
    if d is None:
        raise HttpError(404, 'Disziplin nicht gefunden')
    return d


def _option_dict(o, t: Tournament, cc, gender: str) -> dict:
    s = setup_for(cc, o.custom, t.competition_type, gender)
    return {
        'custom_class_id': o.custom.id if o.custom else None, 'label': o.label,
        'setup_label': ' · '.join(x for x in (s.distance_label, s.face, s.peg) if x) if s else '',
        'forwarding_allowed': o.forwarding_allowed,
    }


def _class_for(contact: ArcherContact, discipline: Discipline, t: Tournament):
    return determine_class(
        discipline, contact.birth_year, contact.gender, t.sport_year, contact.archer.promotion_target or None,
    )


def _class_preview(t: Tournament, archer: Archer | None, gender: str, class_for) -> list[dict]:
    """Ermittelte Klasse und wählbare Klassen je Disziplin. `archer` None = noch nicht im System."""
    registered = set(
        Registration.objects.filter(
            tournament=t, archer=archer, status=Registration.Status.AKTIV,
        ).values_list('discipline_id', flat=True)
    ) if archer else set()
    result = []
    for d in Discipline.objects.all():
        r = class_for(d)
        cc = r.competition_class
        result.append({
            'discipline_id': d.id, 'age_class': r.age_class.name if r.age_class else None,
            'competition_class_id': cc.id if cc else None, 'competition_class_number': cc.number if cc else None,
            'competition_class_name': cc.name if cc else None, 'is_promoted': r.is_promoted,
            'promotion_obsolete': r.promotion_obsolete, 'already_registered': d.id in registered,
            'class_group': ('JUGEND' if cc.age_class.is_youth else 'ERWACHSENE') if cc else None,
            'options': [_option_dict(o, t, cc, gender) for o in t.class_options(cc)],
        })
    return result


@api_controller('/registrant', tags=['Anmeldung'], auth=RegistrantAuth())
class RegistrantController:

    # Login per E-Mail-Link: gleiche Antwort, egal ob die Adresse bekannt ist.
    @route.post('/login', response=MessageSchema, auth=None)
    def request_link(self, request, data: LoginRequestSchema):
        email = data.email.strip().lower()
        try:
            validate_email(email)
        except ValidationError:
            raise HttpError(400, 'Bitte eine gültige E-Mail-Adresse angeben.')
        ip = get_client_ip(request)
        ip_key, mail_key = f'melder_login_ip:{ip}', f'melder_login_mail:{email}'
        if rate_limit_exceeded(ip_key, LOGIN_LIMIT_PER_IP):
            raise HttpError(429, 'Zu viele Anfragen. Bitte später erneut versuchen.')
        rate_limit_record(ip_key, LOGIN_WINDOW)
        if rate_limit_exceeded(mail_key, LOGIN_LIMIT_PER_EMAIL):
            return {'detail': LOGIN_MESSAGE}
        rate_limit_record(mail_key, LOGIN_WINDOW)

        registrant, _ = Registrant.objects.get_or_create(email=email)
        token = MagicLinkToken.issue(registrant, ip)
        send_branded_mail(
            'Dein Anmeldelink für Ibis', 'emails/melder_login.html',
            {'link': f"{settings.FRONTEND_URL}/melder/login?{urlencode({'token': token, 'next': safe_next(data.next)})}",
             'minuten': int(MagicLinkToken.LIFETIME.total_seconds() // 60)},
            [email],
        )
        return {'detail': LOGIN_MESSAGE}

    @route.post('/verify', response=RegistrantTokenSchema, auth=None)
    def verify(self, request, data: VerifySchema):
        """Löst den Link ein (nur per POST nach Klick, damit Mail-Scanner ihn nicht verbrauchen)."""
        now = timezone.now()
        with transaction.atomic():
            link = MagicLinkToken.objects.select_for_update().select_related('registrant').filter(
                token_hash=MagicLinkToken.hash(data.token),
            ).first()
            if link is None or link.used_at is not None or link.expires_at < now:
                raise HttpError(400, 'Der Link ist ungültig oder abgelaufen. Bitte fordere einen neuen an.')
            link.used_at = now
            link.save(update_fields=['used_at'])
            registrant = link.registrant
            registrant.last_login_at = now
            registrant.save(update_fields=['last_login_at'])
        access, exp = issue_token(registrant)
        return {'access': access, 'expires_at': exp, 'email': registrant.email}

    @route.get('/me', response=RegistrantSchema)
    def me(self, request):
        return {'id': request.auth.id, 'email': request.auth.email}

    # ── Meine Schützen ───────────────────────────────────────────────────────

    @route.get('/archers', response=list[ArcherSchema])
    def list_archers(self, request):
        qs = ArcherContact.objects.select_related('archer__federation').filter(registrant=request.auth)
        return [_contact_dict(c) for c in qs]

    @route.post('/archers', response={201: ArcherSchema})
    def add_archer(self, request, data: ArcherInSchema):
        """Legt einen Schützen in „Meine Schützen“ an. Ist die Mitgliedsnummer schon bekannt, wird der
        vorhandene Schütze verknüpft; die Angaben anderer Melder werden dabei nicht offengelegt."""
        federation, member_no, person = clean_archer_input(data)
        with transaction.atomic():
            archer, created = Archer.objects.get_or_create(
                federation=federation, member_no=member_no,
                defaults={**person, 'promotion_target': data.promotion_target},
            )
            if ArcherContact.objects.filter(registrant=request.auth, archer=archer).exists():
                raise HttpError(409, 'Dieser Schütze ist bereits in „Meine Schützen“.')
            if not created and data.promotion_target:
                archer.promotion_target = data.promotion_target
                archer.save(update_fields=['promotion_target', 'updated_at'])
            contact = ArcherContact.objects.create(registrant=request.auth, archer=archer, **person)
        return 201, _contact_dict(contact)

    @route.patch('/archers/{contact_id}', response=ArcherSchema)
    def update_archer(self, request, contact_id: int, data: ArcherUpdateSchema):
        contact = _get_contact(request.auth, contact_id)
        changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
        for key in ('last_name', 'first_name', 'club_name'):
            if key in changes:
                changes[key] = changes[key].strip()
        check_person(changes.get('gender'), changes.get('birth_year'))
        archer = contact.archer
        if 'promotion_target' in changes:
            check_promotion(changes['promotion_target'], changes.get('birth_year', contact.birth_year))
            archer.promotion_target = changes.pop('promotion_target')
        for key, value in changes.items():
            setattr(contact, key, value)
        contact.save()
        # Stammdaten des Schützen nur ändern, wenn kein anderer Melder ihn in seiner Liste hat
        if changes and not archer.contacts.exclude(pk=contact.pk).exists():
            for key, value in changes.items():
                setattr(archer, key, value)
        archer.save()
        return _contact_dict(contact)

    @route.delete('/archers/{contact_id}', response={204: None})
    def remove_archer(self, request, contact_id: int):
        """Entfernt den Schützen nur aus „Meine Schützen“; Anmeldungen bleiben bestehen."""
        _get_contact(request.auth, contact_id).delete()
        return 204, None

    # ── Anmeldungen ──────────────────────────────────────────────────────────

    @route.get('/tournaments/{tournament_id}/class-preview', response=list[ClassPreviewSchema])
    def class_preview(self, request, tournament_id: int, archer_id: int):
        """Ermittelte Klasse je Disziplin für einen Schützen aus „Meine Schützen“."""
        t = _published(tournament_id)
        contact = _get_contact(request.auth, archer_id)
        return _class_preview(t, contact.archer, contact.gender, lambda d: _class_for(contact, d, t))

    @route.post('/tournaments/{tournament_id}/registrations', response={201: RegistrationSchema})
    def register(self, request, tournament_id: int, data: CreateRegistrationSchema):
        t = _published(tournament_id)
        if not registration_open(t):
            raise HttpError(400, 'Der Meldeschluss ist vorbei.')
        if not data.publication_consent:
            raise HttpError(400, 'Ohne Einwilligung zur Veröffentlichung ist keine Anmeldung möglich.')
        contact = _get_contact(request.auth, data.archer_id)
        discipline = _discipline(data.discipline_id)
        result = _class_for(contact, discipline, t)
        if result.promotion_obsolete:
            # Wegfall (02a, 4.2): Ziel ist nicht mehr stärker als die eigene Altersklasse
            contact.archer.promotion_target = ''
            contact.archer.save(update_fields=['promotion_target', 'updated_at'])
        person = {f: getattr(contact, f) for f in ('last_name', 'first_name', 'birth_year', 'gender', 'club_name')}
        r = create_start(t, contact.archer, person, discipline, result, data, registered_by=request.auth)
        workflow.send_receipt(r)
        return 201, _registration_dict(r)

    @route.get('/registrations', response=list[RegistrationSchema])
    def my_registrations(self, request):
        for t in Tournament.objects.filter(
            registrations__registered_by=request.auth, deadline_processed_at__isnull=True,
            registration_deadline__lt=timezone.localdate(),
        ).distinct():
            workflow.process_deadline(t)
        qs = Registration.objects.select_related('tournament', 'discipline', 'competition_class', 'custom_class').filter(
            registered_by=request.auth,
        ).order_by('-tournament__date_from', 'snapshot_last_name')
        return [_registration_dict(r) for r in qs]

    def _own(self, request, registration_id: int) -> Registration:
        r = Registration.objects.select_related('tournament', 'discipline', 'competition_class', 'custom_class', 'registered_by').filter(
            pk=registration_id, registered_by=request.auth,
        ).first()
        if r is None:
            raise HttpError(404, 'Anmeldung nicht gefunden')
        return r

    @route.post('/registrations/{registration_id}/document', response=RegistrationSchema)
    def upload_document(self, request, registration_id: int, file: UploadedFile = File(...)):
        """Schießzettel hochladen oder austauschen (bis zum Meldeschluss). Setzt die Prüfung auf „offen“."""
        r = self._own(request, registration_id)
        t = r.tournament
        if not r.document_required:
            raise HttpError(400, 'Für dieses Turnier ist kein Dokument vorgesehen.')
        if r.status != Registration.Status.AKTIV:
            raise HttpError(400, 'Die Anmeldung ist nicht mehr aktiv.')
        if t.deadline_passed():
            raise HttpError(400, 'Nach dem Meldeschluss kann kein Dokument mehr hochgeladen werden.')
        content, _ = normalize_document(file)
        original = (file.name or content.name)[:255]
        r.delete_document()
        r.document = content
        r.document_filename = original
        r.document_uploaded_at = timezone.now()
        r.document_status = Registration.DocumentStatus.OFFEN
        r.save()
        workflow.unconfirm(r)
        return _registration_dict(r)

    @route.get('/registrations/{registration_id}/document')
    def download_document(self, request, registration_id: int):
        return _serve_document(self._own(request, registration_id))

    @route.post('/registrations/{registration_id}/cancel', response=RegistrationSchema)
    def cancel(self, request, registration_id: int):
        r = Registration.objects.select_related('tournament', 'discipline', 'competition_class', 'custom_class').filter(
            pk=registration_id, registered_by=request.auth,
        ).first()
        if r is None:
            raise HttpError(404, 'Anmeldung nicht gefunden')
        if r.status != Registration.Status.AKTIV:
            raise HttpError(400, 'Die Anmeldung ist nicht mehr aktiv.')
        _check_not_released(r.tournament)
        if r.tournament.deadline_passed():
            raise HttpError(400, 'Nach dem Meldeschluss ist kein Storno mehr möglich.')
        r.status = Registration.Status.STORNIERT
        r.cancelled_at = timezone.now()
        r.save(update_fields=['status', 'cancelled_at'])
        return _registration_dict(r)


# ── Teilnehmerliste (Sportleiter) ────────────────────────────────────────────

def _mismatch(r: Registration) -> bool:
    a = r.archer
    return (
        r.snapshot_last_name.casefold() != a.last_name.casefold()
        or r.snapshot_first_name.casefold() != a.first_name.casefold()
        or r.snapshot_birth_year != a.birth_year
        or r.snapshot_gender != a.gender
    )


def _setup_fields(s) -> dict:
    return {
        'distance_label': s.distance_label if s else '',
        'face': s.face if s else '',
        'peg': s.peg if s else '',
        'merged_into': s.merged_into if s else None,
        # Gruppe = gleiche Entfernung und gleiche Auflage bzw. gleicher Pflock
        'group': f'{s.distance_label}|{s.face}|{s.peg}' if s else '',
    }


def _participant_row(r: Registration, setup=None, possible_duplicate: bool = False) -> dict:
    if setup is None:
        setup = setup_for(r.competition_class, r.custom_class, r.tournament.competition_type, r.snapshot_gender)
    return {
        **_setup_fields(setup),
        'age_class_name': r.competition_class.age_class.name,
        'id': r.id, 'last_name': r.snapshot_last_name, 'first_name': r.snapshot_first_name,
        'birth_year': r.snapshot_birth_year, 'gender': r.snapshot_gender, 'club_name': r.snapshot_club_name,
        'federation_code': r.archer.federation.code, 'member_no': r.archer.member_no,
        'discipline_name': r.discipline.name, 'competition_class_number': r.competition_class.number,
        'competition_class_name': r.competition_class.name, 'is_promoted': r.is_promoted,
        'custom_class_name': r.custom_class.name if r.custom_class else None,
        'forwarding_requested': r.forwarding_requested, 'status': r.status,
        'registrant_email': r.registered_by.email if r.registered_by else None,
        'created_at': r.created_at, 'data_mismatch': _mismatch(r), 'possible_duplicate': possible_duplicate,
        **_requirement_fields(r),
        'needs_review': workflow.needs_review(r),
        'can_reject_document': (
            r.status == Registration.Status.AKTIV and bool(r.document) and not r.tournament.deadline_passed()
        ),
    }


@api_controller('/tournaments', tags=['Turniere'], auth=JWTAuth())
class TournamentRegistrationController:

    @route.get('/{tournament_id}/registrations', response=list[ParticipantSchema])
    def participants(self, request, tournament_id: int):
        t = _get_tournament(request.user, tournament_id, 'view')
        workflow.process_deadline(t)
        return [_participant_row(e.registration, e.setup, e.possible_duplicate) for e in participant_entries(t)]

    @route.get('/{tournament_id}/export/participants')
    def export_participants(self, request, tournament_id: int):
        """Teilnehmerliste als Excel-Datei (aktive Starts, Reihenfolge wie die Liste)."""
        t = _get_tournament(request.user, tournament_id, 'view')
        workflow.process_deadline(t)
        response = HttpResponse(participants_xlsx(t), content_type=XLSX_CONTENT_TYPE)
        response['Content-Disposition'] = f'attachment; filename="teilnehmer-{t.id}.xlsx"'
        response['Cache-Control'] = 'no-store'
        return response

    # ── Nachmeldung und Storno durch den Sportleiter (01, 3.3) ──────────────

    def _for_entry(self, request, tournament_id: int) -> Tournament:
        t = _get_tournament(request.user, tournament_id, 'change')
        if t.status != Tournament.Status.VEROEFFENTLICHT:
            raise HttpError(400, 'Nachmelden ist nur bei veröffentlichten Turnieren möglich.')
        return t

    @route.post('/{tournament_id}/registrations/class-preview', response=list[ClassPreviewSchema])
    def entry_class_preview(self, request, tournament_id: int, data: ArcherInSchema):
        """Klasse je Disziplin für die Nachmeldung. Speichert nichts und zeigt keine gespeicherten Schützendaten."""
        t = self._for_entry(request, tournament_id)
        federation, member_no, person = clean_archer_input(data)
        archer = Archer.objects.filter(federation=federation, member_no=member_no).first()
        return _class_preview(t, archer, person['gender'], lambda d: determine_class(
            d, person['birth_year'], person['gender'], t.sport_year, data.promotion_target or None,
        ))

    @route.post('/{tournament_id}/registrations', response={201: ParticipantSchema})
    def enter_registration(self, request, tournament_id: int, data: EntrySchema):
        """Nachmeldung, auch nach dem Meldeschluss. Sofort bestätigt, Eingangsvoraussetzungen gelten nicht.
        Stammdaten eines schon bekannten Schützen bleiben unverändert (Hinweis „Angaben weichen ab“)."""
        t = self._for_entry(request, tournament_id)
        if not data.publication_consent:
            raise HttpError(400, 'Ohne Einwilligung zur Veröffentlichung ist keine Anmeldung möglich.')
        federation, member_no, person = clean_archer_input(data.archer)
        email = data.email.strip().lower()
        if email:
            try:
                validate_email(email)
            except ValidationError:
                raise HttpError(400, 'Bitte eine gültige E-Mail-Adresse angeben.')
        discipline = _discipline(data.discipline_id)
        result = determine_class(
            discipline, person['birth_year'], person['gender'], t.sport_year, data.archer.promotion_target or None,
        )
        with transaction.atomic():
            archer, _ = Archer.objects.get_or_create(
                federation=federation, member_no=member_no,
                defaults={**person, 'promotion_target': data.archer.promotion_target},
            )
            registrant = Registrant.objects.get_or_create(email=email)[0] if email else None
            r = create_start(
                t, archer, person, discipline, result, data, registered_by=registrant, entered_by=request.user,
            )
        workflow.send_receipt(r)
        return 201, _participant_row(r)

    @route.post('/{tournament_id}/registrations/{registration_id}/cancel', response=ParticipantSchema)
    def cancel_registration(self, request, tournament_id: int, registration_id: int):
        """Storno durch den Sportleiter, auch nach dem Meldeschluss. Der Melder wird per Mail informiert."""
        r = self._registration(request, tournament_id, registration_id)
        if r.status != Registration.Status.AKTIV:
            raise HttpError(400, 'Die Anmeldung ist nicht mehr aktiv.')
        _check_not_released(r.tournament)
        r.status = Registration.Status.STORNIERT
        r.cancelled_at = timezone.now()
        r.save(update_fields=['status', 'cancelled_at'])
        workflow.notify_cancelled(r)
        return _participant_row(r)

    # ── Eingangsvoraussetzungen prüfen (01, 3.3.2) ──────────────────────────

    def _registration(self, request, tournament_id: int, registration_id: int, perm: str = 'change') -> Registration:
        t = _get_tournament(request.user, tournament_id, perm)
        r = t.registrations.select_related(
            'tournament', 'archer__federation', 'discipline', 'competition_class__age_class', 'custom_class', 'registered_by',
        ).filter(pk=registration_id).first()
        if r is None:
            raise HttpError(404, 'Anmeldung nicht gefunden')
        return r

    @route.get('/{tournament_id}/registrations/{registration_id}/document')
    def document(self, request, tournament_id: int, registration_id: int):
        return _serve_document(self._registration(request, tournament_id, registration_id, 'view'))

    @route.post('/{tournament_id}/registrations/{registration_id}/document/accept', response=ParticipantSchema)
    def accept_document(self, request, tournament_id: int, registration_id: int):
        r = self._registration(request, tournament_id, registration_id)
        if r.status != Registration.Status.AKTIV or not r.document:
            raise HttpError(400, 'Es gibt kein Dokument zu prüfen.')
        r.document_status = Registration.DocumentStatus.AKZEPTIERT
        r.document_reject_reason = ''
        r.document_checked_at, r.document_checked_by = timezone.now(), request.user
        r.save()
        workflow.maybe_confirm(r)
        return _participant_row(r)

    @route.post('/{tournament_id}/registrations/{registration_id}/document/reject', response=ParticipantSchema)
    def reject_document(self, request, tournament_id: int, registration_id: int, data: RejectDocumentSchema):
        r = self._registration(request, tournament_id, registration_id)
        if r.status != Registration.Status.AKTIV or not r.document:
            raise HttpError(400, 'Es gibt kein Dokument zu prüfen.')
        if r.tournament.deadline_passed():
            # Späte Ablehnung wäre benachteiligend: Der Teilnehmer könnte nicht mehr reagieren (01, 3.3.2)
            raise HttpError(400, 'Nach dem Meldeschluss kann ein Dokument nicht mehr abgelehnt werden.')
        r.document_status = Registration.DocumentStatus.ABGELEHNT
        r.document_reject_reason = data.reason.strip()
        r.document_checked_at, r.document_checked_by = timezone.now(), request.user
        r.save()
        workflow.unconfirm(r)
        workflow.notify_document_rejected(r)
        return _participant_row(r)

    @route.post('/{tournament_id}/registrations/{registration_id}/payment/confirm', response=ParticipantSchema)
    def confirm_payment(self, request, tournament_id: int, registration_id: int):
        r = self._registration(request, tournament_id, registration_id)
        if not r.tournament.fee_enabled or r.status != Registration.Status.AKTIV:
            raise HttpError(400, 'Für diese Anmeldung ist keine Zahlung zu bestätigen.')
        if not r.payment_confirmed_at:
            r.payment_confirmed_at, r.payment_confirmed_by = timezone.now(), request.user
            r.save(update_fields=['payment_confirmed_at', 'payment_confirmed_by'])
        workflow.maybe_confirm(r)
        return _participant_row(r)

    @route.post('/{tournament_id}/registrations/{registration_id}/payment/revoke', response=ParticipantSchema)
    def revoke_payment(self, request, tournament_id: int, registration_id: int):
        """Versehentlich bestätigte Zahlung zurücknehmen (die Anmeldung wird wieder vorläufig)."""
        r = self._registration(request, tournament_id, registration_id)
        if r.status != Registration.Status.AKTIV:
            raise HttpError(400, 'Die Anmeldung ist nicht mehr aktiv.')
        r.payment_confirmed_at, r.payment_confirmed_by = None, None
        r.save(update_fields=['payment_confirmed_at', 'payment_confirmed_by'])
        workflow.unconfirm(r)
        return _participant_row(r)
