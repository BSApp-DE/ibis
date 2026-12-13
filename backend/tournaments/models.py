"""Turniere (docs/projekt/02a-datenmodell.md, Abschnitt 3.3).

Ein Turnier = genau ein Wettkampf. Liga-Wettkämpfe und Vereinsmeisterschaften sind ebenfalls
Turniere (`kind`). Das Sportjahr (`sport_year`) ist die Referenz für die Klassenzuordnung; es wird
aus dem Beginn vorbelegt und kann um ein Jahr abweichen.

Eingangsvoraussetzungen (01, 3.3.2): Dokument (Schießzettel) und/oder Gebühr. Die Gebühr hängt von der Klassengruppe
(Jugend/Erwachsene) und der Zugehörigkeit ab (`TournamentAffiliation`, `TournamentFee`). Keine Bankdaten.

Wettkampfklassen (01, 3.2.1): Alle WSV-Klassen sind vorbelegt, einzelne können abgewählt werden (`excluded_classes`).
Eigene Klassen (`TournamentClass`) sind Wahlklassen auf Basis von WSV-Klassen mit eigener Entfernung/Auflage; sie werden
je Verein als Vorlage gemerkt (`ClassTemplate`).
"""
import re
import uuid

import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone

from masterdata.models import CompetitionClass, ShootingSetup, shooting_setup, sport_year_for


def _as_date(value) -> datetime.date:
    return datetime.date.fromisoformat(value) if isinstance(value, str) else value


def announcement_upload_to(instance, filename: str) -> str:
    # Zufälliger Name: Der Originalname steht in `announcement_filename`; so landet kein
    # vom Client gewählter Dateiname im Dateisystem.
    return f'announcements/{uuid.uuid4().hex}.pdf'


class Tournament(models.Model):
    class Kind(models.TextChoices):
        TURNIER = 'TURNIER', 'Turnier'
        LIGA = 'LIGA', 'Liga'
        VEREINSMEISTERSCHAFT = 'VEREINSMEISTERSCHAFT', 'Vereinsmeisterschaft'

    class CompetitionType(models.TextChoices):
        HALLE = 'HALLE', 'Halle'
        WA_FREIEN = 'WA_FREIEN', 'WA im Freien'
        FELD = 'FELD', 'Feldbogen'
        THREE_D = '3D', '3D'

    class ValueType(models.TextChoices):
        POINTS = 'POINTS', 'Punkte'
        TIME = 'TIME', 'Zeit'

    class Status(models.TextChoices):
        ENTWURF = 'ENTWURF', 'Entwurf'
        VEROEFFENTLICHT = 'VEROEFFENTLICHT', 'Veröffentlicht'
        ERGEBNISSE_FREIGEGEBEN = 'ERGEBNISSE_FREIGEGEBEN', 'Ergebnisse freigegeben'
        ABGESAGT = 'ABGESAGT', 'Abgesagt'

    verein = models.ForeignKey(
        'vereinsverwaltung.Verein', on_delete=models.PROTECT, related_name='tournaments'
    )
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=30, choices=Kind.choices, default=Kind.TURNIER)
    competition_type = models.CharField(max_length=20, choices=CompetitionType.choices)
    date_from = models.DateField()
    date_to = models.DateField()
    # Referenz für die Klassenzuordnung (Alter = Sportjahr − Geburtsjahr). Vorbelegt aus date_from,
    # abweichend einstellbar (z. B. Turnier im September, das schon zum folgenden Sportjahr zählt)
    sport_year = models.PositiveSmallIntegerField()
    # Meldeschluss ist immer ein ganzer Tag: Anmeldung bis einschließlich dieses Tages (Ortszeit)
    registration_deadline = models.DateField()
    location = models.TextField()

    announcement_pdf = models.FileField(upload_to=announcement_upload_to, null=True, blank=True)
    announcement_filename = models.CharField(max_length=255, blank=True, default='')
    extraction = models.JSONField(null=True, blank=True)

    # Öffentlich = in Turnierliste und Kalender auf der Startseite; sonst nur über den Anmeldelink erreichbar
    is_public = models.BooleanField(default=True)
    forwarding_enabled = models.BooleanField(default=False)
    forwarding_target = models.CharField(max_length=100, blank=True, default='')
    allow_multiple_starts = models.BooleanField(default=False)

    # Eingangsvoraussetzungen (01, 3.3.2)
    requires_document = models.BooleanField(default=False)
    document_hint = models.CharField(max_length=300, blank=True, default='')
    fee_enabled = models.BooleanField(default=False)
    # Gebühr vor Ort: Betrag wird ausgewiesen, ist aber keine Voraussetzung (Anmeldung gleich fix)
    fee_on_site = models.BooleanField(default=False)
    # Idempotenz für den Job zum Meldeschluss bzw. die Erinnerung (registrations.deadline)
    # Abgewählte WSV-Klassen: leer = alle Klassen zugelassen (neue Stammdaten-Klassen sind automatisch dabei)
    excluded_classes = models.ManyToManyField(CompetitionClass, blank=True, related_name='+')
    deadline_processed_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)

    value1_label = models.CharField(max_length=30, default='Ringe')
    value1_type = models.CharField(max_length=10, choices=ValueType.choices, default=ValueType.POINTS)
    value2_enabled = models.BooleanField(default=False)
    value2_label = models.CharField(max_length=30, blank=True, default='')
    value2_type = models.CharField(
        max_length=10, choices=ValueType.choices, blank=True, default=''
    )

    status = models.CharField(max_length=30, choices=Status.choices, default=Status.ENTWURF)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='+'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_from', 'title']
        verbose_name = 'Turnier'
        verbose_name_plural = 'Turniere'

    def __str__(self):
        return f'{self.title} ({self.date_from:%d.%m.%Y})'

    def save(self, *args, **kwargs):
        if not self.sport_year:
            self.sport_year = sport_year_for(_as_date(self.date_from))
        super().save(*args, **kwargs)

    def deadline_passed(self) -> bool:
        return timezone.localdate() > self.registration_deadline

    @property
    def requires_fee(self) -> bool:
        """Gebühr als Eingangsvoraussetzung (nicht bei „Gebühr vor Ort“)."""
        return self.fee_enabled and not self.fee_on_site

    @property
    def has_requirements(self) -> bool:
        return self.requires_document or self.requires_fee

    def fee_for(self, is_youth: bool, affiliation_id: int | None):
        """Betrag aus der Gebührentabelle oder None."""
        group = TournamentFee.ClassGroup.JUGEND if is_youth else TournamentFee.ClassGroup.ERWACHSENE
        fee = self.fees.filter(class_group=group, affiliation_id=affiliation_id).first()
        return fee.amount if fee else None

    def missing_fees(self) -> list[str]:
        """Fehlende Einträge der Gebührentabelle (Klassengruppe × Zugehörigkeit)."""
        if not self.fee_enabled:
            return []
        affiliations = list(self.affiliations.all()) or [None]
        have = {(f.class_group, f.affiliation_id) for f in self.fees.all()}
        missing = []
        for group in TournamentFee.ClassGroup:
            for a in affiliations:
                if (group.value, a.id if a else None) not in have:
                    missing.append(f'{group.label}{" / " + a.name if a else ""}')
        return missing

    def class_options(self, cc: CompetitionClass | None) -> list['ClassOption']:
        """Wählbare Klassen für einen Schützen, dessen WSV-Klasse `cc` ist: die WSV-Klasse (falls nicht abgewählt)
        und alle eigenen Klassen mit `cc` als Basisklasse. Leer = keine Anmeldung möglich."""
        if cc is None:
            return []
        options = []
        if not self.excluded_classes.filter(pk=cc.pk).exists():
            options.append(ClassOption(None, f'{cc.number} {cc.name}', True))
        for c in self.custom_classes.filter(base_classes=cc):
            options.append(ClassOption(c, c.name, c.forwarding_allowed))
        return options

    def delete_announcement(self) -> None:
        if self.announcement_pdf:
            self.announcement_pdf.delete(save=False)
        self.announcement_pdf = None
        self.announcement_filename = ''
        self.extraction = None


class TournamentAffiliation(models.Model):
    """Zugehörigkeit für die Gebühr, z. B. „Vereinsmitglied“ / „Extern“. Der Melder wählt sie bei der Anmeldung."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='affiliations')
    name = models.CharField(max_length=60)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']
        constraints = [models.UniqueConstraint(fields=['tournament', 'name'], name='uniq_affiliation_name')]
        verbose_name = 'Zugehörigkeit'
        verbose_name_plural = 'Zugehörigkeiten'

    def __str__(self):
        return self.name


class TournamentFee(models.Model):
    """Gebührentabelle: Klassengruppe × Zugehörigkeit (leer = ohne Zugehörigkeit) → Betrag."""

    class ClassGroup(models.TextChoices):
        JUGEND = 'JUGEND', 'Jugend'
        ERWACHSENE = 'ERWACHSENE', 'Erwachsene'

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='fees')
    class_group = models.CharField(max_length=20, choices=ClassGroup.choices)
    affiliation = models.ForeignKey(TournamentAffiliation, null=True, blank=True, on_delete=models.CASCADE, related_name='fees')
    amount = models.DecimalField(max_digits=7, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['tournament', 'class_group', 'affiliation'], name='uniq_fee'),
        ]
        verbose_name = 'Gebühr'
        verbose_name_plural = 'Gebühren'


def distance_from_label(label: str) -> int | None:
    """Größte Zahl aus „18 m“ bzw. „5–40 m“ (für die Sortierung der Teilnehmerliste)."""
    numbers = [int(n) for n in re.findall(r'\d+', label or '')]
    return max(numbers) if numbers else None


class _ClassSetupFields(models.Model):
    """Eigene Klasse: Name, Basisklassen (WSV), Entfernung/Auflage bzw. Pflock, Weitermeldung."""

    name = models.CharField(max_length=100)
    base_classes = models.ManyToManyField(CompetitionClass, related_name='+')
    distance_label = models.CharField(max_length=20, blank=True, default='')
    face = models.CharField(max_length=20, blank=True, default='')
    peg = models.CharField(max_length=10, blank=True, default='')
    forwarding_allowed = models.BooleanField(default=False)

    class Meta:
        abstract = True

    def __str__(self):
        return self.name

    @property
    def setup_label(self) -> str:
        return ' · '.join(x for x in (self.distance_label, self.face, self.peg) if x)


class ClassTemplate(_ClassSetupFields):
    """Vorlage für eine eigene Klasse, je Verein gemerkt (wird beim Speichern eines Turniers aktualisiert)."""

    verein = models.ForeignKey('vereinsverwaltung.Verein', on_delete=models.CASCADE, related_name='class_templates')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        constraints = [models.UniqueConstraint(fields=['verein', 'name'], name='uniq_class_template')]
        verbose_name = 'Vorlage eigene Klasse'
        verbose_name_plural = 'Vorlagen eigene Klassen'


class TournamentClass(_ClassSetupFields):
    """Eigene Klasse in einem Turnier (Kopie der Vorlage; spätere Änderungen der Vorlage wirken nicht zurück)."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='custom_classes')
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'name']
        constraints = [models.UniqueConstraint(fields=['tournament', 'name'], name='uniq_tournament_class')]
        verbose_name = 'Eigene Klasse'
        verbose_name_plural = 'Eigene Klassen'

    def shooting_setup(self) -> ShootingSetup:
        return ShootingSetup(distance_from_label(self.distance_label), self.distance_label, self.face, self.peg, None)


class ClassOption:
    """Eine wählbare Klasse bei der Anmeldung: WSV-Klasse (`custom` None) oder eigene Klasse."""

    def __init__(self, custom: TournamentClass | None, label: str, forwarding_allowed: bool):
        self.custom = custom
        self.label = label
        self.forwarding_allowed = forwarding_allowed


def setup_for(competition_class: CompetitionClass, custom: TournamentClass | None, competition_type: str | None,
              gender: str) -> ShootingSetup | None:
    """Entfernung/Auflage eines Starts: bei eigener Klasse deren Angaben, sonst aus der WSV-Tabelle."""
    if custom is not None:
        return custom.shooting_setup()
    return shooting_setup(competition_class, competition_type, gender)
