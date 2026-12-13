"""Excel-Export der Teilnehmerliste (01, 3.7): reine Daten, ein Blatt, eine Zeile je aktivem Start."""
import io

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

from masterdata.models import ShootingSetup, face_rank
from tournaments.models import Tournament

from .models import Registration
from .services import ParticipantEntry, participant_entries

ARCHERS_PER_TARGET = 4
# Ab dieser Größe schießen alle Schützen einer Scheibe auf dieselbe Auflage (01, 3.3.3)
SHARED_FACE_MIN_SIZE = 60

XLSX_CONTENT_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def _yes_no(value) -> str:
    return 'ja' if value else 'nein'


def _paid(r: Registration) -> str:
    return _yes_no(r.payment_confirmed_at) if r.fee_amount else ''


PARTICIPANT_COLUMNS = [
    ('Entfernung', lambda e: e.setup.distance_label if e.setup else ''),
    ('Auflage/Pflock', lambda e: (e.setup.face or e.setup.peg) if e.setup else ''),
    ('Klasse-Nr.', lambda e: e.registration.competition_class.number),
    ('Klasse', lambda e: e.registration.competition_class.name),
    ('Eigene Klasse', lambda e: e.registration.custom_class.name if e.registration.custom_class else ''),
    ('Gewertet bei', lambda e: e.setup.merged_into if e.setup else None),
    ('Disziplin', lambda e: e.registration.discipline.name),
    ('Landesverband', lambda e: e.registration.archer.federation.code),
    ('Mitgliedsnr.', lambda e: e.registration.archer.member_no),
    ('Nachname', lambda e: e.registration.snapshot_last_name),
    ('Vorname', lambda e: e.registration.snapshot_first_name),
    ('Jahrgang', lambda e: e.registration.snapshot_birth_year),
    ('Geschlecht', lambda e: e.registration.snapshot_gender),
    ('Verein', lambda e: e.registration.snapshot_club_name),
    ('Höhermeldung', lambda e: _yes_no(e.registration.is_promoted)),
    ('Weitermeldung', lambda e: _yes_no(e.registration.forwarding_requested)),
    ('Anmeldenummer', lambda e: e.registration.reference),
    ('Stand', lambda e: 'bestätigt' if e.registration.confirmed_at else 'vorläufig'),
    ('Zugehörigkeit', lambda e: e.registration.affiliation_name),
    ('Gebühr', lambda e: e.registration.fee_amount),
    ('Bezahlt', lambda e: _paid(e.registration)),
    ('E-Mail Melder', lambda e: e.registration.registered_by.email if e.registration.registered_by else ''),
]


def _write_row(ws, row: int, values: list) -> None:
    for col, value in enumerate(values, start=1):
        if value is None or value == '':
            continue
        cell = ws.cell(row=row, column=col)
        if isinstance(value, str):
            # Angaben der Melder immer als Text: „=…“ darf in Excel nie als Formel ausgeführt werden
            cell.value = ILLEGAL_CHARACTERS_RE.sub('', value)
            cell.data_type = 's'
        else:
            cell.value = value


def to_xlsx(title: str, columns: list[tuple], entries: list[ParticipantEntry]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title
    _write_row(ws, 1, [name for name, _ in columns])
    for i, entry in enumerate(entries, start=2):
        _write_row(ws, i, [get(entry) for _, get in columns])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def shares_face(setup: ShootingSetup) -> bool:
    """Gemeinsame Auflage: ganze Auflagen ab 60 cm, unabhängig von der Entfernung. Spots (z. B. Compound 50 m, 80er Spot mit 6 Ringen)
    hängen dagegen zu viert auf der Scheibe, eine je Schütze."""
    negative_size, is_spot = face_rank(setup.face)
    return not is_spot and -negative_size >= SHARED_FACE_MIN_SIZE


def target_assignment(entries: list[ParticipantEntry]) -> dict[int, tuple[int, str]]:
    """Scheibe und Position (A–D) je Anmeldung (01, 3.3.3), aus der Reihenfolge der Teilnehmerliste berechnet.

    Höchstens vier Schützen je Scheibe, ob auf gemeinsamer oder eigener Auflage (`shares_face`); bei neuer Entfernung oder Auflage beginnt eine neue Scheibe. Ohne Einteilung
    bleiben Feldbogen und 3D (Pflöcke statt fester Scheiben) und Klassen ohne Angabe. Nicht gespeichert: Nach weiteren
    Anmeldungen oder Stornos verschiebt sich die Einteilung.
    """
    out = {}
    target, used, previous = 0, 0, None
    for e in entries:
        if e.setup is None or e.setup.peg or not e.setup.face:
            continue
        group = (e.setup.distance_label, e.setup.face)
        if group != previous or used == ARCHERS_PER_TARGET:
            target, used, previous = target + 1, 0, group
        out[e.registration.id] = (target, 'ABCD'[used])
        used += 1
    return out


def participants_xlsx(t: Tournament) -> bytes:
    entries = [e for e in participant_entries(t) if e.registration.status == Registration.Status.AKTIV]
    targets = target_assignment(entries)
    # Nur hier, nicht in der Ergebnisliste: Nachträgliche Stornos würden die Einteilung des Turniertags verfälschen
    columns = [
        ('Scheibe', lambda e: targets.get(e.registration.id, (None, ''))[0]),
        ('Position', lambda e: targets.get(e.registration.id, (None, ''))[1]),
        ('Auflage gemeinsam', lambda e: _yes_no(shares_face(e.setup)) if e.registration.id in targets else ''),
        *PARTICIPANT_COLUMNS,
    ]
    return to_xlsx('Teilnehmer', columns, entries)
