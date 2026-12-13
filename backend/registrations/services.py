"""Gemeinsame Logik für Anmeldungen: Melder-Anmeldung, Nachmeldung durch den Sportleiter, Teilnehmerliste und Export."""
from dataclasses import dataclass

from django.db import IntegrityError, transaction
from django.utils import timezone
from ninja.errors import HttpError

from masterdata.models import (
    PEG_ORDER,
    PROMOTION_TARGETS,
    ClassResult,
    Discipline,
    Federation,
    Gender,
    ShootingSetup,
    face_rank,
    find_age_class,
    sport_year_for,
)
from tournaments.models import Tournament, setup_for

from .models import Archer, Registrant, Registration


# ── Schützendaten ────────────────────────────────────────────────────────────

def check_person(gender: str | None, birth_year: int | None) -> None:
    if gender is not None and gender not in Gender.values:
        raise HttpError(400, 'Ungültiges Geschlecht.')
    if birth_year is not None and not (1900 <= birth_year <= timezone.localdate().year):
        raise HttpError(400, 'Ungültiger Jahrgang.')


def check_promotion(target: str, birth_year: int) -> None:
    """Höhermeldung nur, wenn sie für die aktuelle Altersklasse zulässig ist (01b)."""
    if not target:
        return
    own = find_age_class(birth_year, sport_year_for(timezone.localdate()))
    if own is None or not own.promotable or target not in PROMOTION_TARGETS.get(own.code, set()):
        raise HttpError(400, 'Für diese Altersklasse ist diese Höhermeldung nicht möglich.')


def clean_archer_input(data) -> tuple[Federation, str, dict]:
    """Prüft Angaben zu einem Schützen (`ArcherInSchema`). Rückgabe: Verband, normalisierte Mitgliedsnummer, Person."""
    federation = Federation.objects.filter(pk=data.federation_id).first()
    if federation is None:
        raise HttpError(400, 'Unbekannter Landesverband.')
    member_no = Federation.normalize_member_no(data.member_no)
    if not federation.member_no_valid(member_no):
        raise HttpError(400, f'Ungültige Mitgliedsnummer. {federation.member_no_hint}'.strip())
    check_person(data.gender, data.birth_year)
    check_promotion(data.promotion_target, data.birth_year)
    person = {
        'last_name': data.last_name.strip(), 'first_name': data.first_name.strip(),
        'birth_year': data.birth_year, 'gender': data.gender, 'club_name': data.club_name.strip(),
    }
    if not person['last_name'] or not person['first_name']:
        raise HttpError(400, 'Bitte Vor- und Nachnamen angeben.')
    return federation, member_no, person


# ── Start anlegen ────────────────────────────────────────────────────────────

def create_start(
    t: Tournament, archer: Archer, person: dict, discipline: Discipline, result: ClassResult, data,
    registered_by: Registrant | None, entered_by=None,
) -> Registration:
    """Legt einen Start an: Klasse, Dublette, Mehrfachstart, Gebühr, Anmeldenummer.

    `person` = Angaben für den Snapshot, `data` = `StartFields`. Mit `entered_by` (Nachmeldung durch den Sportleiter)
    gelten die Eingangsvoraussetzungen nicht, der Start ist sofort bestätigt.
    """
    cc = result.competition_class
    if cc is None:
        raise HttpError(400, 'Für diesen Schützen gibt es in dieser Disziplin keine Wettkampfklasse.')
    options = t.class_options(cc)
    if not options:
        raise HttpError(400, f'Die Klasse {cc.number} {cc.name} ist in diesem Turnier nicht ausgeschrieben.')
    option = next((o for o in options if (o.custom.id if o.custom else None) == data.custom_class_id), None)
    if option is None:
        raise HttpError(400, 'Bitte eine der angebotenen Klassen wählen.')

    active = Registration.objects.filter(tournament=t, archer=archer, status=Registration.Status.AKTIV)
    if active.filter(discipline=discipline).exists():
        raise HttpError(409, 'Dieser Schütze ist in dieser Disziplin bereits angemeldet.')
    if active.exists() and not t.allow_multiple_starts:
        raise HttpError(400, 'Bei diesem Turnier ist nur ein Start je Schütze möglich.')

    affiliation, fee_amount = None, None
    if t.fee_enabled:
        affiliations = list(t.affiliations.all())
        if affiliations:
            affiliation = next((a for a in affiliations if a.id == data.affiliation_id), None)
            if affiliation is None:
                raise HttpError(400, 'Bitte die Zugehörigkeit für die Gebühr wählen.')
        fee_amount = t.fee_for(cc.age_class.is_youth, affiliation.id if affiliation else None)
        if fee_amount is None:
            raise HttpError(400, 'Für diese Klasse ist keine Gebühr hinterlegt. Bitte den Ausrichter informieren.')

    r = Registration(
        affiliation=affiliation, affiliation_name=affiliation.name if affiliation else '', fee_amount=fee_amount,
        tournament=t, archer=archer, discipline=discipline, competition_class=cc, is_promoted=result.is_promoted,
        custom_class=option.custom,
        forwarding_requested=data.forwarding_requested and t.forwarding_enabled and option.forwarding_allowed,
        snapshot_last_name=person['last_name'], snapshot_first_name=person['first_name'],
        snapshot_birth_year=person['birth_year'], snapshot_gender=person['gender'],
        snapshot_club_name=person['club_name'], registered_by=registered_by, entered_by=entered_by,
        publication_consent_at=timezone.now(),
    )
    # Vorläufig nur, wenn für diese Anmeldung etwas offen ist (Gebühr 0 € → keine Überweisung)
    if not (r.document_required or r.payment_required):
        r.confirmed_at = timezone.now()
    try:
        with transaction.atomic():
            Tournament.objects.select_for_update().get(pk=t.pk)  # Anmeldenummern fortlaufend vergeben
            last = Registration.objects.filter(tournament=t).order_by('-reference_no').first()
            r.reference_no = (last.reference_no if last else 0) + 1
            r.save()
    except IntegrityError:
        raise HttpError(409, 'Dieser Schütze ist in dieser Disziplin bereits angemeldet.')
    return r


# ── Teilnehmerliste ──────────────────────────────────────────────────────────

@dataclass
class ParticipantEntry:
    registration: Registration
    setup: ShootingSetup | None
    possible_duplicate: bool


def participant_entries(t: Tournament) -> list[ParticipantEntry]:
    """Alle Anmeldungen in der Reihenfolge der Scheibeneinteilung (01, 3.3.3), gleich für Liste und Export:
    Entfernung (kurz zuerst) → Auflage bzw. Pflock → Altersklasse → Klasse → Name.
    Zusammengelegte Klassen („bXXX“) schießen wie die Zielklasse."""
    registrations = list(t.registrations.select_related(
        'archer__federation', 'discipline', 'competition_class__age_class', 'custom_class', 'registered_by',
    ))

    # „möglicherweise doppelt gemeldet“: gleicher Name + Jahrgang, aber anderer Schütze (Mitgliedsnummer)
    def person_key(r):
        return r.snapshot_last_name.casefold(), r.snapshot_first_name.casefold(), r.snapshot_birth_year

    persons: dict[tuple, set[int]] = {}
    for r in registrations:
        if r.status == Registration.Status.AKTIV:
            persons.setdefault(person_key(r), set()).add(r.archer_id)

    setups: dict[tuple, ShootingSetup | None] = {}

    def setup_of(r):
        key = (r.competition_class_id, r.custom_class_id, r.snapshot_gender)
        if key not in setups:
            setups[key] = setup_for(r.competition_class, r.custom_class, t.competition_type, r.snapshot_gender)
        return setups[key]

    def sort_key(r):
        s = setup_of(r)
        return (
            s is None,
            s.distance_m if s and s.distance_m is not None else 999,
            face_rank(s.face) if s else (0, 0),
            PEG_ORDER.get(s.peg, 9) if s else 9,
            r.custom_class_id is not None,  # eigene Klassen nach den WSV-Klassen derselben Scheibe
            r.competition_class.age_class.sort_order,
            r.competition_class.number,
            r.snapshot_last_name.casefold(),
            r.snapshot_first_name.casefold(),
        )

    registrations.sort(key=sort_key)
    return [ParticipantEntry(r, setup_of(r), len(persons.get(person_key(r), ())) > 1) for r in registrations]
