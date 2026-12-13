"""Eingangsvoraussetzungen (01, 3.3.2): Bestätigung, Ablehnung zum Meldeschluss, Erinnerung, Mails.

- Ohne Voraussetzungen ist eine Anmeldung sofort bestätigt (`confirmed_at`).
- Gebühr 0 € (z. B. Vereinsmitglieder): Die Überweisung entfällt als Voraussetzung (`Registration.payment_required`).
- Nachmeldungen durch den Sportleiter (`entered_by`) haben keine Voraussetzungen und sind sofort bestätigt.
- Mit Voraussetzungen ist sie vorläufig, bis das Dokument **akzeptiert** und/oder die Zahlung **bestätigt** ist.
  Dann geht die Mail „Finale Bestätigung der Anmeldung“.
- Nach dem Meldeschluss wird abgelehnt, wenn kein Dokument vorliegt, es abgelehnt ist oder die Zahlung fehlt.
  Ein hochgeladenes, ungeprüftes Dokument gilt dabei als gültig.
- Erinnerung an die Sportleiter einige Tage vor dem Meldeschluss, wenn noch etwas zu prüfen ist.

`process_deadline` und `send_reminders` sind idempotent. Sie laufen täglich per `manage.py process_registrations`
und zusätzlich beim Öffnen der Listen (falls der Job nicht eingerichtet ist).
"""
import datetime
import logging

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from backend.mail_utils import send_branded_mail
from tournaments.models import Tournament

from . import mail_texts
from .models import Registration

log = logging.getLogger(__name__)

REMINDER_DAYS_BEFORE = 3
DOC = Registration.DocumentStatus


def open_items(r: Registration) -> list[str]:
    """Was fehlt noch zur finalen Bestätigung? Codes für Frontend und Mails."""
    items = []
    if r.document_required:
        if not r.document:
            items.append('DOKUMENT_FEHLT')
        elif r.document_status == DOC.ABGELEHNT:
            items.append('DOKUMENT_ABGELEHNT')
        elif r.document_status != DOC.AKZEPTIERT:
            items.append('DOKUMENT_OFFEN')
    if r.payment_required and not r.payment_confirmed_at:
        items.append('ZAHLUNG_OFFEN')
    return items


OPEN_ITEM_TEXT = {
    'DOKUMENT_FEHLT': 'Schießzettel hochladen',
    'DOKUMENT_OFFEN': 'Schießzettel wird geprüft',
    'DOKUMENT_ABGELEHNT': 'Schießzettel wurde abgelehnt – bitte einen neuen hochladen',
    'ZAHLUNG_OFFEN': 'Gebühr überweisen',
}


def needs_review(r: Registration) -> bool:
    """Für die Ansicht „zu prüfen“: hochgeladenes, ungeprüftes Dokument oder offene Zahlung."""
    if r.status != Registration.Status.AKTIV:
        return False
    items = open_items(r)
    return 'DOKUMENT_OFFEN' in items or 'ZAHLUNG_OFFEN' in items


TEMPLATES = {
    'EINGANG_BESTAETIGT': 'emails/anmeldung_eingang.html',
    'EINGANG_VORLAEUFIG': 'emails/anmeldung_eingang.html',
    'BESTAETIGT': 'emails/anmeldung_bestaetigt.html',
    'DOKUMENT_ABGELEHNT': 'emails/dokument_abgelehnt.html',
    'ABGELEHNT': 'emails/anmeldung_abgelehnt.html',
    'STORNIERT': 'emails/anmeldung_storniert.html',
}


def build_mail(r, kind: str, text: mail_texts.Text | None = None) -> tuple[str, str, dict]:
    """(Betreff, Template, Kontext) einer Melder-Mail. `text` = abweichender Text (Vorschau), sonst der gültige."""
    text = text or mail_texts.effective_text(r.tournament, kind)
    values = mail_texts.values_for(r)
    context = {
        'r': r, 't': r.tournament, 'open_items': [OPEN_ITEM_TEXT[i] for i in open_items(r)],
        'deadline': r.tournament.registration_deadline,
        'intro': mail_texts.to_html(text.intro, values), 'outro': mail_texts.to_html(text.outro, values),
    }
    subject = mail_texts.substitute(text.subject, values).replace('\n', ' ').strip()[:200]
    return subject, TEMPLATES[kind], context


def _mail(r: Registration, kind: str) -> None:
    if r.registered_by is None:
        return
    try:
        subject, template, context = build_mail(r, kind)
        send_branded_mail(subject, template, context, [r.registered_by.email])
    except Exception:  # Mailfehler dürfen die Aktion nicht zurückrollen
        log.exception('Mail an Melder fehlgeschlagen (Anmeldung %s)', r.id)


def send_receipt(r: Registration) -> None:
    _mail(r, 'EINGANG_BESTAETIGT' if r.confirmed_at else 'EINGANG_VORLAEUFIG')


def maybe_confirm(r: Registration) -> bool:
    """Bestätigt die Anmeldung, sobald alle Voraussetzungen erfüllt sind, und schickt die finale Bestätigung."""
    if r.status != Registration.Status.AKTIV or r.confirmed_at or open_items(r):
        return False
    r.confirmed_at = timezone.now()
    r.save(update_fields=['confirmed_at'])
    _mail(r, 'BESTAETIGT')
    return True


def unconfirm(r: Registration) -> None:
    """Voraussetzung nicht mehr erfüllt (neues Dokument, Zahlung zurückgenommen) → wieder vorläufig."""
    if r.confirmed_at and open_items(r):
        r.confirmed_at = None
        r.save(update_fields=['confirmed_at'])


def notify_document_rejected(r: Registration) -> None:
    _mail(r, 'DOKUMENT_ABGELEHNT')


def notify_cancelled(r: Registration) -> None:
    """Storno durch den Sportleiter (nicht beim eigenen Storno des Melders)."""
    _mail(r, 'STORNIERT')


def rejection_reason(r: Registration) -> str | None:
    """Grund für die Ablehnung zum Meldeschluss oder None. Ungeprüftes Dokument gilt als gültig."""
    reasons = []
    if r.document_required and (not r.document or r.document_status == DOC.ABGELEHNT):
        reasons.append('kein gültiger Schießzettel' if r.document else 'kein Schießzettel hochgeladen')
    if r.payment_required and not r.payment_confirmed_at:
        reasons.append('Gebühr nicht eingegangen')
    return ' und '.join(reasons) if reasons else None


def process_deadline(t: Tournament) -> int:
    """Lehnt nach dem Meldeschluss Anmeldungen ohne erfüllte Voraussetzungen ab. Rückgabe: Anzahl Ablehnungen."""
    if t.status != Tournament.Status.VEROEFFENTLICHT:  # abgesagt/Entwurf: keine Ablehnungsmails
        return 0
    if t.deadline_processed_at or not t.deadline_passed() or not t.has_requirements:
        return 0
    rejected = []
    with transaction.atomic():
        locked = Tournament.objects.select_for_update().get(pk=t.pk)
        if locked.deadline_processed_at:
            return 0
        qs = locked.registrations.select_related('tournament', 'registered_by').filter(
            status=Registration.Status.AKTIV, confirmed_at__isnull=True,
        )
        for r in qs:
            reason = rejection_reason(r)
            if reason:
                r.status = Registration.Status.ABGELEHNT
                r.rejection_reason = f'Zum Meldeschluss: {reason}.'
                r.save(update_fields=['status', 'rejection_reason'])
                rejected.append(r)
        locked.deadline_processed_at = timezone.now()
        locked.save(update_fields=['deadline_processed_at'])
        t.deadline_processed_at = locked.deadline_processed_at
    for r in rejected:
        _mail(r, 'ABGELEHNT')
    return len(rejected)


def review_count(t: Tournament) -> tuple[int, int]:
    """(ungeprüfte Dokumente, offene Zahlungen) der aktiven Anmeldungen."""
    docs = pays = 0
    for r in t.registrations.filter(status=Registration.Status.AKTIV).select_related('tournament'):
        items = open_items(r)
        docs += 'DOKUMENT_OFFEN' in items
        pays += 'ZAHLUNG_OFFEN' in items
    return docs, pays


def send_reminders(today: datetime.date | None = None) -> int:
    """Erinnert die Sportleiter des Ausrichters bis zu REMINDER_DAYS_BEFORE Tage vor dem Meldeschluss."""
    today = today or timezone.localdate()
    sent = 0
    qs = Tournament.objects.select_related('verein').filter(
        status=Tournament.Status.VEROEFFENTLICHT, reminder_sent_at__isnull=True,
        registration_deadline__gte=today,
        registration_deadline__lte=today + datetime.timedelta(days=REMINDER_DAYS_BEFORE),
    )
    for t in qs:
        if not t.has_requirements:
            continue
        docs, pays = review_count(t)
        if docs == 0 and pays == 0:
            continue
        emails = [u.email for u in t.verein.mitarbeiter.filter(is_active=True) if u.email]
        if emails:
            try:
                send_branded_mail(
                    f'Noch zu prüfen bis Meldeschluss: {t.title}', 'emails/erinnerung_pruefung.html',
                    {'t': t, 'docs': docs, 'pays': pays,
                     'link': f'{settings.FRONTEND_URL}/verwaltung/turniere/{t.id}/teilnehmer?pruefen=1'},
                    emails,
                )
            except Exception:
                log.exception('Erinnerungsmail fehlgeschlagen (Turnier %s)', t.id)
                continue
        t.reminder_sent_at = timezone.now()
        t.save(update_fields=['reminder_sent_at'])
        sent += 1
    return sent
