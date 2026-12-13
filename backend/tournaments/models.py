"""Turniere (docs/projekt/02a-datenmodell.md, Abschnitt 3.3).

Ein Turnier = genau ein Wettkampf. Liga-Wettkämpfe und Vereinsmeisterschaften sind ebenfalls
Turniere (`kind`). Das Sportjahr (`sport_year`) ist die Referenz für die Klassenzuordnung; es wird
aus dem Beginn vorbelegt und kann um ein Jahr abweichen. Die Eingangsvoraussetzungen folgen mit der Anmeldung.
"""
import uuid

import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone

from masterdata.models import sport_year_for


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

    forwarding_enabled = models.BooleanField(default=False)
    forwarding_target = models.CharField(max_length=100, blank=True, default='')
    allow_multiple_starts = models.BooleanField(default=False)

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

    def delete_announcement(self) -> None:
        if self.announcement_pdf:
            self.announcement_pdf.delete(save=False)
        self.announcement_pdf = None
        self.announcement_filename = ''
        self.extraction = None
