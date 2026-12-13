"""Stammdaten: Disziplinen, Altersklassen, Wettkampfklassen (docs/projekt/02a-datenmodell.md, 3.2).

Die Klassen hängen **nicht** an einem Sportjahr, sondern am Alter: Alter = Sportjahr − Geburtsjahr.
Referenz ist das Sportjahr des Turniers (`sport_year_for`). Die Jahrgänge einer Klasse ergeben sich
daraus für jedes Sportjahr neu (`AgeClass.birth_years`).
"""
import datetime

from django.conf import settings
from django.db import models


def sport_year_for(day: datetime.date) -> int:
    """Sportjahr eines Datums. Das Sportjahr N beginnt am 1. des Monats `SPORT_YEAR_START_MONTH`
    (WSV/DSB: Oktober) im Jahr N−1. Beispiel: 15.11.2026 → 2027, 19.07.2026 → 2026."""
    start_month = getattr(settings, 'SPORT_YEAR_START_MONTH', 10)
    return day.year + 1 if day.month >= start_month else day.year


class Gender(models.TextChoices):
    M = 'M', 'männlich'
    W = 'W', 'weiblich'


class Discipline(models.Model):
    """Disziplin = Bogenart."""

    code = models.CharField(max_length=2, unique=True)
    name = models.CharField(max_length=50)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'name']
        verbose_name = 'Disziplin'
        verbose_name_plural = 'Disziplinen'

    def __str__(self):
        return self.name


class AgeClass(models.Model):
    """Altersklasse über das im Sportjahr erreichte Alter (DSB-SpO 0.7.1)."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=50)
    name_m = models.CharField(max_length=50, help_text='Bezeichnung männlich, z. B. „Herren“')
    name_w = models.CharField(max_length=50, help_text='Bezeichnung weiblich, z. B. „Damen“')
    min_age = models.PositiveSmallIntegerField(default=0)
    max_age = models.PositiveSmallIntegerField(null=True, blank=True, help_text='leer = nach oben offen')
    # Höhermeldung (01b): Leistungsstärke und ob eine Höhermeldung aus dieser Klasse möglich ist
    strength = models.PositiveSmallIntegerField(default=0)
    promotable = models.BooleanField(default=False)
    # Gebührengruppe (01, 3.3.2): Schüler, Jugend, Junioren = Jugend
    is_youth = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['sort_order']
        verbose_name = 'Altersklasse'
        verbose_name_plural = 'Altersklassen'

    def __str__(self):
        return self.name

    def birth_years(self, sport_year: int) -> tuple[int | None, int | None]:
        """Jahrgänge (ältester, jüngster) für ein Sportjahr.
        None = offen: („und älter“ bzw. „und jünger“), z. B. 2027: Senioren (None, 1961), Schüler C (2017, None)."""
        youngest = sport_year - self.min_age if self.min_age > 0 else None
        oldest = sport_year - self.max_age if self.max_age is not None else None
        return oldest, youngest

    def birth_years_label(self, sport_year: int) -> str:
        oldest, youngest = self.birth_years(sport_year)
        if oldest is None:
            return f'{youngest} und älter'
        if youngest is None:
            return f'{oldest} und jünger'
        return f'{oldest} – {youngest}'

    def contains_age(self, age: int) -> bool:
        return age >= self.min_age and (self.max_age is None or age <= self.max_age)


class CompetitionClassQuerySet(models.QuerySet):
    def valid_in(self, sport_year: int):
        return self.filter(
            models.Q(valid_from__isnull=True) | models.Q(valid_from__lte=sport_year),
            models.Q(valid_until__isnull=True) | models.Q(valid_until__gte=sport_year),
        )


class CompetitionClass(models.Model):
    """Wettkampfklasse = Disziplin × Altersklasse × Geschlecht. `gender` leer = gemeinsame m/w-Wertung."""

    number = models.PositiveSmallIntegerField(unique=True)
    name = models.CharField(max_length=100)
    discipline = models.ForeignKey(Discipline, on_delete=models.PROTECT, related_name='classes')
    age_class = models.ForeignKey(AgeClass, on_delete=models.PROTECT, related_name='classes')
    gender = models.CharField(max_length=1, choices=Gender.choices, blank=True, default='')
    # Gültigkeit in Sportjahren, z. B. Traditioneller Bogen erst ab 2027; leer = unbegrenzt
    valid_from = models.PositiveSmallIntegerField(null=True, blank=True)
    valid_until = models.PositiveSmallIntegerField(null=True, blank=True)

    objects = CompetitionClassQuerySet.as_manager()

    class Meta:
        ordering = ['discipline__sort_order', 'age_class__sort_order', 'number']
        verbose_name = 'Wettkampfklasse'
        verbose_name_plural = 'Wettkampfklassen'

    def __str__(self):
        return f'{self.number} {self.name}'


def find_age_class(birth_year: int, sport_year: int) -> AgeClass | None:
    age = sport_year - birth_year
    return next((a for a in AgeClass.objects.all() if a.contains_age(age)), None)


def find_competition_class(
    discipline: Discipline, birth_year: int, gender: str, sport_year: int
) -> CompetitionClass | None:
    """Klassenermittlung ohne Höhermeldung (02a, 4.1). None = in dieser Disziplin keine Klasse."""
    age_class = find_age_class(birth_year, sport_year)
    if age_class is None:
        return None
    qs = CompetitionClass.objects.valid_in(sport_year).filter(discipline=discipline, age_class=age_class)
    return qs.filter(gender=gender).first() or qs.filter(gender='').first()
