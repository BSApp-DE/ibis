"""Excel-Export der Teilnehmerliste (01, 3.7): reine Daten, ein Blatt, eine Zeile je aktivem Start."""
import io

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

from tournaments.models import Tournament

from .models import Registration
from .services import ParticipantEntry, participant_entries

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


def participants_xlsx(t: Tournament) -> bytes:
    entries = [e for e in participant_entries(t) if e.registration.status == Registration.Status.AKTIV]
    return to_xlsx('Teilnehmer', PARTICIPANT_COLUMNS, entries)
