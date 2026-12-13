"""Excel-Exporte (01, 3.7): Ergebnisliste (wie die Teilnehmerliste, dazu Werte und Platz) und Weitermeldeliste."""
import datetime

from registrations.exports import PARTICIPANT_COLUMNS, to_xlsx
from tournaments.models import Tournament

from .models import Result
from .ranking import RankedEntry, ranked_entries


def _value(value: int | None, value_type: str):
    """Zeiten als Excel-Dauer ([h]:mm:ss), damit sich damit rechnen lässt."""
    if value is None or value_type != Tournament.ValueType.TIME:
        return value
    return datetime.timedelta(seconds=value)


def _unique(names: list[str]) -> list[str]:
    """Frei gewählte Bezeichnungen dürfen nicht mit vorhandenen Spalten zusammenfallen."""
    out = []
    for name in names:
        candidate, n = name, 2
        while candidate in out:
            candidate, n = f'{name} ({n})', n + 1
        out.append(candidate)
    return out


def _result_columns(t: Tournament) -> list[tuple]:
    columns = [
        ('Wertung', lambda x: x.group.title),
        ('Platz', lambda x: x.rank),
        (t.value1_label, lambda x: _value(x.result.value_1, t.value1_type) if x.result else None),
    ]
    if t.value2_enabled:
        columns.append((t.value2_label, lambda x: _value(x.result.value_2, t.value2_type) if x.result else None))
    columns.append(('Ergebnisstatus', lambda x: x.result.get_status_display() if x.result else 'offen'))
    return columns


def _xlsx(title: str, columns: list[tuple], rows: list[RankedEntry]) -> bytes:
    names = _unique([name for name, _ in columns])
    return to_xlsx(title, list(zip(names, [get for _, get in columns])), rows)


def _participant_columns(names: set[str] | None = None) -> list[tuple]:
    return [
        (name, lambda x, get=get: get(x.entry)) for name, get in PARTICIPANT_COLUMNS if names is None or name in names
    ]


def results_xlsx(t: Tournament) -> bytes:
    return _xlsx('Ergebnisse', _participant_columns() + _result_columns(t), ranked_entries(t))


FORWARDING_COLUMNS = {
    'Klasse-Nr.', 'Klasse', 'Eigene Klasse', 'Disziplin', 'Landesverband', 'Mitgliedsnr.', 'Nachname', 'Vorname',
    'Jahrgang', 'Geschlecht', 'Verein', 'Höhermeldung', 'Entfernung', 'Auflage/Pflock',
}


def forwarded(t: Tournament) -> list[RankedEntry]:
    """Weitergemeldete Starts (02a, 4.4a): Weitermeldung gewünscht und Ergebnis OK."""
    rows = [
        x for x in ranked_entries(t)
        if x.registration.forwarding_requested and x.result and x.result.status == Result.Status.OK
    ]
    rows.sort(key=lambda x: (x.group.sort_key, x.rank, x.registration.snapshot_last_name.casefold()))
    return rows


def forwarding_xlsx(t: Tournament) -> bytes:
    return _xlsx('Weitermeldung', _participant_columns(FORWARDING_COLUMNS) + _result_columns(t)[:-1], forwarded(t))
