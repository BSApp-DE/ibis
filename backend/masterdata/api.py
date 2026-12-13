"""Stammdaten lesen (öffentlich, keine personenbezogenen Daten; wird auch für die Anmeldung gebraucht).

Die Jahrgänge werden je Sportjahr aus den Altersgrenzen berechnet (Alter = Sportjahr − Geburtsjahr).
Gepflegt werden die Stammdaten im Django-Admin.
"""
import datetime

from django.conf import settings
from ninja.errors import HttpError
from ninja_extra import api_controller, route

from .models import AgeClass, ClassSetup, CompetitionClass, CompetitionRule, Discipline, Federation, sport_year_for
from .schemas import (
    AgeClassSchema,
    ClassTableSchema,
    CompetitionClassSchema,
    DisciplineSchema,
    FederationSchema,
    SportYearSchema,
)


def _sport_year(value: int | None) -> int:
    year = value or sport_year_for(datetime.date.today())
    if not 1900 <= year <= 2200:
        raise HttpError(400, 'Ungültiges Sportjahr')
    return year


def _years(a: AgeClass, sport_year: int) -> dict:
    oldest, youngest = a.birth_years(sport_year)
    return {
        'birth_year_from': oldest,
        'birth_year_to': youngest,
        'birth_years_label': a.birth_years_label(sport_year),
    }


def _sport_year_start(year: int) -> datetime.date:
    month = getattr(settings, 'SPORT_YEAR_START_MONTH', 10)
    return datetime.date(year - 1 if month > 1 else year, month, 1)


def _cell(s: ClassSetup) -> dict:
    return {
        'championship': s.championship, 'arrows': s.arrows, 'distance_label': s.distance_label, 'face': s.face,
        'face_option': s.face_option, 'peg': s.peg, 'team': s.team, 'merged_into': s.merged_into,
    }


def _row_label(c: CompetitionClass, pair: bool) -> str:
    a = c.age_class
    if pair:
        return f'{a.name} m+w'  # getrennte Einzelwertung
    if not c.gender:
        return f'{a.name} m/w'  # gemeinsame Einzelwertung
    return a.name_w if c.gender == 'W' else a.name_m


def class_table(sport_year: int) -> dict:
    """Klassentabelle wie „WSV-Jahrgangsstufen“: je Disziplin die Klassen mit Jahrgängen und je Wettkampf
    Meisterschaft, Pfeile, Entfernung, Auflage bzw. Pflock und Mannschaft. m/w-Klassen derselben Altersklasse
    mit gleichen Angaben stehen wie im PDF in einer Zeile („24/25 Schüler C m+w“)."""
    setups: dict[int, dict[str, dict]] = {}
    for s in ClassSetup.objects.all():
        setups.setdefault(s.competition_class_id, {})[s.competition_type] = _cell(s)
    rules: dict[int, dict[str, str]] = {}
    for r in CompetitionRule.objects.all():
        rules.setdefault(r.discipline_id, {})[r.competition_type] = r.spo_ref
    classes = list(CompetitionClass.objects.select_related('discipline', 'age_class'))
    out = []
    for d in Discipline.objects.all():
        own = [c for c in classes if c.discipline_id == d.id]
        rows, i = [], 0
        while i < len(own):
            c = own[i]
            nxt = own[i + 1] if i + 1 < len(own) else None
            pair = (
                nxt is not None and c.age_class.is_youth and nxt.age_class_id == c.age_class_id
                and c.gender == 'M' and nxt.gender == 'W' and setups.get(c.id, {}) == setups.get(nxt.id, {})
            )
            members = [c, nxt] if pair else [c]
            rows.append({
                'numbers': [m.number for m in members], 'label': _row_label(c, pair),
                'birth_years_label': c.age_class.birth_years_label(sport_year), 'cells': setups.get(c.id, {}),
            })
            i += len(members)
        out.append({'code': d.code, 'name': d.name, 'rules': rules.get(d.id, {}), 'rows': rows})
    return {'sport_year': sport_year, 'starts_on': _sport_year_start(sport_year).isoformat(), 'disciplines': out}


@api_controller('/masterdata', tags=['Stammdaten'], auth=None)
class MasterdataController:

    @route.get('/sport-year', response=SportYearSchema)
    def get_sport_year(self, request, date: datetime.date | None = None):
        """Sportjahr zu einem Datum (Standard: heute) mit Beginn und Ende."""
        year = sport_year_for(date or datetime.date.today())
        month = getattr(settings, 'SPORT_YEAR_START_MONTH', 10)
        starts = datetime.date(year - 1 if month > 1 else year, month, 1)
        ends = datetime.date(starts.year + 1, month, 1) - datetime.timedelta(days=1)
        return {'sport_year': year, 'starts_on': starts.isoformat(), 'ends_on': ends.isoformat()}

    @route.get('/class-table', response=ClassTableSchema)
    def get_class_table(self, request, sport_year: int | None = None):
        """Klassentabelle (ersetzt das PDF „WSV-Jahrgangsstufen“), Jahrgänge für das Sportjahr."""
        return class_table(_sport_year(sport_year))

    @route.get('/federations', response=list[FederationSchema])
    def list_federations(self, request):
        return [
            {'id': f.id, 'code': f.code, 'name': f.name, 'member_no_pattern': f.member_no_pattern,
             'member_no_hint': f.member_no_hint, 'is_default': f.is_default}
            for f in Federation.objects.all()
        ]

    @route.get('/disciplines', response=list[DisciplineSchema])
    def list_disciplines(self, request):
        return [{'id': d.id, 'code': d.code, 'name': d.name} for d in Discipline.objects.all()]

    @route.get('/age-classes', response=list[AgeClassSchema])
    def list_age_classes(self, request, sport_year: int | None = None):
        year = _sport_year(sport_year)
        return [
            {'id': a.id, 'code': a.code, 'name': a.name, 'min_age': a.min_age,
             'max_age': a.max_age, 'is_youth': a.is_youth, **_years(a, year)}
            for a in AgeClass.objects.all()
        ]

    @route.get('/classes', response=list[CompetitionClassSchema])
    def list_classes(self, request, sport_year: int | None = None, competition_type: str | None = None):
        """Wettkampfklassen mit den Jahrgängen dieses Sportjahrs; mit `competition_type` auch Entfernung/Auflage."""
        year = _sport_year(sport_year)
        qs = CompetitionClass.objects.select_related('discipline', 'age_class')
        setups = {}
        if competition_type:
            for s in ClassSetup.objects.filter(competition_type=competition_type):
                setups[s.competition_class_id] = (
                    f'wie {s.merged_into}' if s.merged_into
                    else ' · '.join(x for x in (s.distance_label, s.face, s.peg) if x)
                )
        return [
            {'id': c.id, 'number': c.number, 'name': c.name,
             'discipline_code': c.discipline.code, 'discipline_name': c.discipline.name,
             'age_class_code': c.age_class.code, 'age_class_name': c.age_class.name,
             'gender': c.gender, **_years(c.age_class, year), 'setup_label': setups.get(c.id, '')}
            for c in qs
        ]
