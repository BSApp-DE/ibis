"""Stammdaten lesen (öffentlich, keine personenbezogenen Daten; wird auch für die Anmeldung gebraucht).

Die Jahrgänge werden je Sportjahr aus den Altersgrenzen berechnet (Alter = Sportjahr − Geburtsjahr).
Gepflegt werden die Stammdaten im Django-Admin.
"""
import datetime

from django.conf import settings
from ninja.errors import HttpError
from ninja_extra import api_controller, route

from .models import AgeClass, ClassSetup, CompetitionClass, Discipline, Federation, sport_year_for
from .schemas import (
    AgeClassSchema,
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
