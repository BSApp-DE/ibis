"""Mailtexte pflegen (Sportleiter): je Verein (Standard des Vereins) und je Turnier (überschreibt den Vereinstext).

- `GET /vereine/{id}/mail-texts`, `PUT|DELETE /vereine/{id}/mail-texts/{kind}` (DELETE = zurück auf Standard)
- `GET /tournaments/{id}/mail-texts`, `PUT|DELETE /tournaments/{id}/mail-texts/{kind}` (DELETE = Vereinstext verwenden)
- `POST …/mail-texts/{kind}/preview`: rendert die Mail mit dem übergebenen Text und Beispieldaten (speichert nichts)
"""
import datetime
from decimal import Decimal
from types import SimpleNamespace

from django.conf import settings
from django.template.loader import render_to_string
from ninja.errors import HttpError
from ninja_extra import api_controller, route
from ninja_jwt.authentication import JWTAuth
from pydantic import BaseModel, Field

from tournaments.api import _check_verein, _get_tournament

from . import mail_texts
from .models import MailText
from .workflow import OPEN_ITEM_TEXT, build_mail


class MailTextIn(BaseModel):
    subject: str = Field(min_length=1, max_length=mail_texts.MAX_SUBJECT)
    intro: str = Field(default='', max_length=mail_texts.MAX_TEXT)
    outro: str = Field(default='', max_length=mail_texts.MAX_TEXT)


class TextValues(BaseModel):
    subject: str
    intro: str
    outro: str


class MailTextOut(TextValues):
    kind: str
    label: str
    source: str  # TURNIER, VEREIN, STANDARD
    inherited: TextValues  # was ohne eigenen Text gilt (Vereinstext bzw. Standard)


class PlaceholderOut(BaseModel):
    key: str
    description: str


class MailTextsOut(BaseModel):
    placeholders: list[PlaceholderOut]
    texts: list[MailTextOut]


class PreviewOut(BaseModel):
    subject: str
    html: str


def _kind(kind: str) -> str:
    if kind not in mail_texts.KINDS:
        raise HttpError(404, 'Unbekannte Mail')
    return kind


def _validate(data: MailTextIn) -> MailTextIn:
    unknown = mail_texts.unknown_placeholders(data.subject, data.intro, data.outro)
    if unknown:
        allowed = ', '.join('{' + k + '}' for k in mail_texts.PLACEHOLDERS)
        raise HttpError(400, f'Unbekannter Platzhalter: {", ".join("{" + u + "}" for u in unknown)}. Erlaubt: {allowed}.')
    return MailTextIn(subject=data.subject.strip(), intro=data.intro.strip(), outro=data.outro.strip())


def _values(t: mail_texts.Text) -> dict:
    return {'subject': t.subject, 'intro': t.intro, 'outro': t.outro}


def _out(kind: str, own: mail_texts.Text, inherited: mail_texts.Text) -> dict:
    return {**_values(own), 'kind': kind, 'label': mail_texts.KINDS[kind]['label'], 'source': own.source,
            'inherited': _values(inherited)}


def _placeholders() -> list[dict]:
    return [{'key': k, 'description': v} for k, v in mail_texts.PLACEHOLDERS.items()]


def _can(user, perm: str) -> None:
    if not (user.is_staff or user.has_perm(f'tournaments.{perm}_tournament')):
        raise HttpError(403, 'Forbidden')


def _sample_registration(tournament) -> SimpleNamespace:
    """Beispielanmeldung für die Vorschau (keine echten Personendaten)."""
    today = datetime.date.today()
    t = tournament or SimpleNamespace(
        title='Hallenturnier 2027', date_from=today + datetime.timedelta(days=30),
        date_to=today + datetime.timedelta(days=30), location='Sporthalle Musterstadt',
        registration_deadline=today + datetime.timedelta(days=20), requires_document=True, fee_on_site=False,
        verein=None,
    )
    # Gebühr nur, wenn das Turnier eine hat (Vorschau für den Verein: Beispiel mit Gebühr)
    with_fee = tournament is None or tournament.fee_enabled
    fee = Decimal('12.00') if with_fee else None
    r = SimpleNamespace(
        tournament=t, snapshot_first_name='Max', snapshot_last_name='Mustermann', snapshot_birth_year=1990,
        custom_class=None, competition_class=SimpleNamespace(number=10, name='Recurve Herren'), is_promoted=False,
        reference='A-0042', fee_amount=fee, affiliation_name='',
        payment_required=with_fee and (tournament is None or tournament.requires_fee),
        payment_purpose=f'{t.title[:60]} – A-0042', confirmed_at=None,
        document_reject_reason='Ergebnis nicht lesbar', rejection_reason='Zum Meldeschluss: Gebühr nicht eingegangen.',
        document_required=t.requires_document, document=None, document_status='', payment_confirmed_at=None, registered_by=None,
    )
    return r


def _preview(kind: str, data: MailTextIn, tournament=None, verein=None) -> dict:
    r = _sample_registration(tournament)
    if verein is not None:
        r.tournament.verein = verein
    text = mail_texts.Text(data.subject, data.intro, data.outro, '')
    # offene Punkte der Beispielanmeldung passend zur Mail
    items = []
    if kind == 'EINGANG_VORLAEUFIG':
        items = [i for i, on in (('DOKUMENT_FEHLT', r.tournament.requires_document), ('ZAHLUNG_OFFEN', r.payment_required))
                 if on] or ['DOKUMENT_FEHLT']
    subject, template, context = build_mail(r, kind, text)
    context['open_items'] = [OPEN_ITEM_TEXT[i] for i in items]
    html = render_to_string(template, {'frontend_url': settings.FRONTEND_URL, **context})
    return {'subject': subject, 'html': html}


@api_controller('/vereine', tags=['Mailtexte'], auth=JWTAuth())
class VereinMailTextController:

    @route.get('/{verein_id}/mail-texts', response=MailTextsOut)
    def list_texts(self, request, verein_id: int):
        _can(request.user, 'view')
        verein = _check_verein(request.user, verein_id)
        texts = [_out(k, mail_texts.verein_text(verein, k), mail_texts.default_text(k)) for k in mail_texts.KINDS]
        return {'placeholders': _placeholders(), 'texts': texts}

    @route.put('/{verein_id}/mail-texts/{kind}', response=MailTextOut)
    def save_text(self, request, verein_id: int, kind: str, data: MailTextIn):
        _can(request.user, 'change')
        verein = _check_verein(request.user, verein_id)
        data = _validate(data)
        MailText.objects.update_or_create(
            verein=verein, kind=_kind(kind), defaults={**data.model_dump(), 'updated_by': request.user},
        )
        return _out(kind, mail_texts.verein_text(verein, kind), mail_texts.default_text(kind))

    @route.delete('/{verein_id}/mail-texts/{kind}', response=MailTextOut)
    def reset_text(self, request, verein_id: int, kind: str):
        _can(request.user, 'change')
        verein = _check_verein(request.user, verein_id)
        MailText.objects.filter(verein=verein, kind=_kind(kind)).delete()
        return _out(kind, mail_texts.default_text(kind), mail_texts.default_text(kind))

    @route.post('/{verein_id}/mail-texts/{kind}/preview', response=PreviewOut)
    def preview(self, request, verein_id: int, kind: str, data: MailTextIn):
        _can(request.user, 'view')
        verein = _check_verein(request.user, verein_id)
        return _preview(_kind(kind), _validate(data), verein=verein)


@api_controller('/tournaments', tags=['Mailtexte'], auth=JWTAuth())
class TournamentMailTextController:

    @route.get('/{tournament_id}/mail-texts', response=MailTextsOut)
    def list_texts(self, request, tournament_id: int):
        t = _get_tournament(request.user, tournament_id, 'view')
        texts = [_out(k, mail_texts.effective_text(t, k), mail_texts.verein_text(t.verein, k)) for k in mail_texts.KINDS]
        return {'placeholders': _placeholders(), 'texts': texts}

    @route.put('/{tournament_id}/mail-texts/{kind}', response=MailTextOut)
    def save_text(self, request, tournament_id: int, kind: str, data: MailTextIn):
        t = _get_tournament(request.user, tournament_id, 'change')
        data = _validate(data)
        MailText.objects.update_or_create(
            tournament=t, kind=_kind(kind), defaults={**data.model_dump(), 'updated_by': request.user},
        )
        return _out(kind, mail_texts.effective_text(t, kind), mail_texts.verein_text(t.verein, kind))

    @route.delete('/{tournament_id}/mail-texts/{kind}', response=MailTextOut)
    def reset_text(self, request, tournament_id: int, kind: str):
        t = _get_tournament(request.user, tournament_id, 'change')
        MailText.objects.filter(tournament=t, kind=_kind(kind)).delete()
        return _out(kind, mail_texts.effective_text(t, kind), mail_texts.verein_text(t.verein, kind))

    @route.post('/{tournament_id}/mail-texts/{kind}/preview', response=PreviewOut)
    def preview(self, request, tournament_id: int, kind: str, data: MailTextIn):
        t = _get_tournament(request.user, tournament_id, 'view')
        return _preview(_kind(kind), _validate(data), tournament=t)
