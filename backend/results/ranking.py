"""Rangliste (02a, 4.4).

- Zusammengelegte Klassen („bXXX“) werden bei der Zielklasse gewertet.
- Eigene Klassen haben eine eigene Wertung, getrennt je WSV-Basisklasse.
- Sortierung nach Wert 1, dann Wert 2 (Punkte absteigend, Zeit aufsteigend); sonst gleicher Platz (1, 2, 2, 4).
- „Nicht angetreten“ und „Disqualifiziert“ stehen ohne Platz am Ende.
"""
from dataclasses import dataclass, field

from masterdata.models import CompetitionClass
from registrations.models import Registration
from registrations.services import ParticipantEntry, participant_entries
from tournaments.models import Tournament

from .models import Result


@dataclass
class RankedEntry:
    entry: ParticipantEntry
    result: Result | None
    group: 'RankingGroup'
    rank: int | None = None

    @property
    def registration(self) -> Registration:
        return self.entry.registration


@dataclass
class RankingGroup:
    """Eine Wertung: Zielklasse, bei eigenen Klassen zusätzlich deren Bezeichnung."""
    key: tuple
    title: str
    sort_key: tuple
    entries: list[RankedEntry] = field(default_factory=list)


def _value_key(value: int | None, value_type: str) -> tuple:
    """Besser = kleiner. Fehlender Wert steht hinten."""
    if value is None:
        return (1, 0)
    return (0, value if value_type == Tournament.ValueType.TIME else -value)


def _performance(result: Result, t: Tournament) -> tuple:
    key = (_value_key(result.value_1, t.value1_type),)
    return key + ((_value_key(result.value_2, t.value2_type),) if t.value2_enabled else ())


_STATUS_ORDER = {Result.Status.OK: 0, Result.Status.NICHT_ANGETRETEN: 1, Result.Status.DISQUALIFIZIERT: 2}


def ranked_entries(t: Tournament) -> list[RankedEntry]:
    """Alle aktiven Starts mit Ergebnis, Wertung und Platz, in der Reihenfolge der Teilnehmerliste."""
    entries = [e for e in participant_entries(t) if e.registration.status == Registration.Status.AKTIV]
    results = {r.registration_id: r for r in Result.objects.filter(registration__tournament=t)}
    classes = {c.number: c for c in CompetitionClass.objects.select_related('discipline', 'age_class')}
    groups: dict[tuple, RankingGroup] = {}
    ranked = []
    for e in entries:
        r = e.registration
        custom = r.custom_class
        own = classes[r.competition_class.number]
        target = own if custom or not (e.setup and e.setup.merged_into) else classes.get(e.setup.merged_into, own)
        key = (custom.id if custom else None, target.id)
        if key not in groups:
            label = f'{target.number} {target.name}'
            groups[key] = RankingGroup(
                key, f'{custom.name} – {label}' if custom else label,
                (target.discipline.sort_order, custom is not None, custom.name if custom else '',
                 target.age_class.sort_order, target.number),
            )
        item = RankedEntry(e, results.get(r.id), groups[key])
        groups[key].entries.append(item)
        ranked.append(item)

    for group in groups.values():
        scored = [x for x in group.entries if x.result and x.result.status == Result.Status.OK]
        scored.sort(key=lambda x: _performance(x.result, t))
        previous = None
        for position, x in enumerate(scored, start=1):
            performance = _performance(x.result, t)
            x.rank = previous.rank if previous and _performance(previous.result, t) == performance else position
            previous = x
    return ranked


def ranking_groups(ranked: list[RankedEntry]) -> list[RankingGroup]:
    """Wertungen in fester Reihenfolge, nur Starts mit Ergebnis, nach Platz sortiert."""
    groups = {id(x.group): x.group for x in ranked}.values()
    out = []
    for g in sorted(groups, key=lambda g: g.sort_key):
        rows = [x for x in g.entries if x.result]
        rows.sort(key=lambda x: (
            _STATUS_ORDER[x.result.status], x.rank or 0,
            x.registration.snapshot_last_name.casefold(), x.registration.snapshot_first_name.casefold(),
        ))
        if rows:
            out.append(RankingGroup(g.key, g.title, g.sort_key, rows))
    return out
