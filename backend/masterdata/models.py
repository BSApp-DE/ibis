"""Stammdaten: Disziplinen, Altersklassen, Wettkampfklassen (docs/projekt/02a-datenmodell.md, 3.2).

Die Klassen hängen **nicht** an einem Sportjahr, sondern am Alter: Alter = Sportjahr − Geburtsjahr.
Referenz ist das Sportjahr des Turniers (`sport_year_for`). Die Jahrgänge einer Klasse ergeben sich
daraus für jedes Sportjahr neu (`AgeClass.birth_years`).
"""
import datetime
import re
from dataclasses import dataclass

from django.conf import settings
from django.db import models

DEFAULT_MEMBER_NO_PATTERN = r'^[0-9A-Za-z]{4,20}$'


def sport_year_for(day: datetime.date) -> int:
    """Sportjahr eines Datums. Das Sportjahr N beginnt am 1. des Monats `SPORT_YEAR_START_MONTH`
    (WSV/DSB: Oktober) im Jahr N−1. Beispiel: 15.11.2026 → 2027, 19.07.2026 → 2026."""
    start_month = getattr(settings, 'SPORT_YEAR_START_MONTH', 10)
    return day.year + 1 if day.month >= start_month else day.year


class Gender(models.TextChoices):
    M = 'M', 'männlich'
    W = 'W', 'weiblich'


class Federation(models.Model):
    """Landesverband. Die Mitgliedsnummer des eigenen Landesverbands ist Pflicht (Versicherung)."""

    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    member_no_pattern = models.CharField(
        max_length=100, default=DEFAULT_MEMBER_NO_PATTERN,
        help_text='Regulärer Ausdruck für die Mitgliedsnummer (nach Entfernen von Leerzeichen, Punkten, Bindestrichen)',
    )
    member_no_hint = models.CharField(max_length=200, blank=True, default='')
    is_default = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'name']
        verbose_name = 'Landesverband'
        verbose_name_plural = 'Landesverbände'

    def __str__(self):
        return f'{self.code} – {self.name}'

    @staticmethod
    def normalize_member_no(value: str) -> str:
        return re.sub(r'[\s.\-/]', '', value or '')

    def member_no_valid(self, normalized: str) -> bool:
        try:
            return re.fullmatch(self.member_no_pattern, normalized) is not None
        except re.error:
            return re.fullmatch(DEFAULT_MEMBER_NO_PATTERN, normalized) is not None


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


class CompetitionClass(models.Model):
    """Wettkampfklasse = Disziplin × Altersklasse × Geschlecht. `gender` leer = gemeinsame m/w-Wertung."""

    number = models.PositiveSmallIntegerField(unique=True)
    name = models.CharField(max_length=100)
    discipline = models.ForeignKey(Discipline, on_delete=models.PROTECT, related_name='classes')
    age_class = models.ForeignKey(AgeClass, on_delete=models.PROTECT, related_name='classes')
    gender = models.CharField(max_length=1, choices=Gender.choices, blank=True, default='')

    class Meta:
        ordering = ['discipline__sort_order', 'age_class__sort_order', 'number']
        verbose_name = 'Wettkampfklasse'
        verbose_name_plural = 'Wettkampfklassen'

    def __str__(self):
        return f'{self.number} {self.name}'


class ClassSetup(models.Model):
    """Entfernung und Auflage (Halle/Freien) bzw. Pflock (Feld/3D) einer Klasse je Wettkampf (WSV-Tabelle).

    `merged_into` = „bXXX“: Die Klasse wird bei Klasse XXX gewertet und schießt wie diese
    („10/11“ = männlich bei 10, weiblich bei 11).
    """

    class CompetitionType(models.TextChoices):
        HALLE = 'HALLE', 'Halle'
        WA_FREIEN = 'WA_FREIEN', 'WA im Freien'
        FELD = 'FELD', 'Feldbogen'
        THREE_D = '3D', '3D'

    competition_class = models.ForeignKey(CompetitionClass, on_delete=models.CASCADE, related_name='setups')
    competition_type = models.CharField(max_length=20, choices=CompetitionType.choices)
    distance_m = models.PositiveSmallIntegerField(null=True, blank=True)  # bei Bereichen: größte Entfernung
    distance_label = models.CharField(max_length=20, blank=True, default='')  # „18 m“, „5–40 m“
    face = models.CharField(max_length=20, blank=True, default='')  # „122 cm“, „80er Spot“, „Spots“
    peg = models.CharField(max_length=10, blank=True, default='')  # Feld/3D: gelb, blau, rot
    merged_into = models.CharField(max_length=20, blank=True, default='')
    # Weitere Angaben der WSV-Tabelle (nur Anzeige, Seite „Wettkampfklassen“)
    championship = models.CharField(max_length=20, blank=True, default='')  # „bis Meisterschaft“: LM, DM, LM/DM, DM m/w
    arrows = models.CharField(max_length=20, blank=True, default='')  # „2x 36“, „2x/1x 36“
    team = models.CharField(max_length=20, blank=True, default='')  # Mannschaft: M, gem. M, M*, b10+11
    face_option = models.CharField(max_length=30, blank=True, default='')  # „wahlweise Vegas-Spot“

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['competition_class', 'competition_type'], name='uniq_class_setup'),
        ]
        verbose_name = 'Entfernung/Auflage'
        verbose_name_plural = 'Entfernungen/Auflagen'

    def __str__(self):
        return f'{self.competition_class.number} {self.competition_type}: {self.distance_label} {self.face or self.peg}'


class CompetitionRule(models.Model):
    """Regelwerksverweis je Disziplin und Wettkampf (Spaltenkopf der WSV-Tabelle, z. B. „6.10.“ oder „RP (6.17.)“)."""

    discipline = models.ForeignKey(Discipline, on_delete=models.CASCADE, related_name='rules')
    competition_type = models.CharField(max_length=20, choices=ClassSetup.CompetitionType.choices)
    spo_ref = models.CharField(max_length=30)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['discipline', 'competition_type'], name='uniq_competition_rule'),
        ]
        verbose_name = 'Regelwerksverweis'
        verbose_name_plural = 'Regelwerksverweise'

    def __str__(self):
        return f'{self.discipline.code} {self.competition_type}: {self.spo_ref}'


@dataclass
class ShootingSetup:
    distance_m: int | None
    distance_label: str
    face: str
    peg: str
    merged_into: int | None  # Klassennummer, bei der gewertet wird


PEG_ORDER = {'gelb': 0, 'blau': 1, 'rot': 2}


def face_rank(face: str) -> tuple[int, int]:
    """Größere Auflagen zuerst, bei gleicher Größe die ganze Auflage vor dem Spot. „Spots“ = 40er Spot."""
    m = re.search(r'\d+', face)
    size = int(m[0]) if m else (40 if face else 0)
    return (-size, 1 if 'spot' in face.lower() else 0)


def shooting_setup(cc: CompetitionClass, competition_type: str | None, gender: str) -> ShootingSetup | None:
    """Entfernung/Auflage einer Klasse im Wettkampf; zusammengelegte Klassen („bXXX“) schießen wie die Zielklasse."""
    if not competition_type:
        return None
    merged = None
    for _ in range(4):
        s = ClassSetup.objects.filter(competition_class=cc, competition_type=competition_type).first()
        if s is None:
            return None
        if not s.merged_into:
            return ShootingSetup(s.distance_m, s.distance_label, s.face, s.peg, merged)
        targets = s.merged_into.split('/')
        number = int(targets[1] if gender == 'W' and len(targets) > 1 else targets[0])
        merged = merged or number
        cc = CompetitionClass.objects.filter(number=number).first()
        if cc is None:
            return None
    return None


def find_age_class(birth_year: int, sport_year: int) -> AgeClass | None:
    age = sport_year - birth_year
    return next((a for a in AgeClass.objects.all() if a.contains_age(age)), None)


# Höhermeldung (01b, R2/R3): mögliche Ziele je eigener Altersklasse, immer im selben Geschlecht
PROMOTION_TARGETS = {
    'JUNIOREN': {'HERREN_DAMEN'},
    'MASTER': {'HERREN_DAMEN'},
    'SENIOREN': {'MASTER', 'HERREN_DAMEN'},
}


def promotion_applies(own: AgeClass, target_code: str | None) -> bool:
    """Gilt die Höhermeldung für diese eigene Altersklasse? (promotable, erlaubtes und stärkeres Ziel)"""
    if not target_code or not own.promotable or target_code not in PROMOTION_TARGETS.get(own.code, set()):
        return False
    target = AgeClass.objects.filter(code=target_code).first()
    return target is not None and target.strength > own.strength


def promotion_obsolete(own: AgeClass, target_code: str | None) -> bool:
    """Wegfall (02a, 4.2): Das Ziel ist nicht mehr stärker als die eigene Altersklasse (z. B. Junior wird Herr)."""
    if not target_code:
        return False
    target = AgeClass.objects.filter(code=target_code).first()
    return target is None or target.strength <= own.strength or target.code == own.code


@dataclass
class ClassResult:
    competition_class: CompetitionClass | None
    age_class: AgeClass | None
    is_promoted: bool = False
    promotion_obsolete: bool = False


def determine_class(
    discipline: Discipline, birth_year: int, gender: str, sport_year: int, promotion_target: str | None = None
) -> ClassResult:
    """Klassenermittlung (02a, 4.1): Alter im Sportjahr → Altersklasse → ggf. Höhermeldung → Wettkampfklasse."""
    own = find_age_class(birth_year, sport_year)
    if own is None:
        return ClassResult(None, None)
    obsolete = promotion_obsolete(own, promotion_target)
    promoted = promotion_applies(own, promotion_target)
    age_class = AgeClass.objects.get(code=promotion_target) if promoted else own
    qs = CompetitionClass.objects.filter(discipline=discipline, age_class=age_class)
    cc = qs.filter(gender=gender).first() or qs.filter(gender='').first()
    return ClassResult(cc, age_class, promoted, obsolete)


def find_competition_class(
    discipline: Discipline, birth_year: int, gender: str, sport_year: int
) -> CompetitionClass | None:
    """Klassenermittlung ohne Höhermeldung. None = in dieser Disziplin keine Klasse."""
    return determine_class(discipline, birth_year, gender, sport_year).competition_class
