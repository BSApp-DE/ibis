"""Turniere (docs/projekt/02a-datenmodell.md, Abschnitt 3.3).

Ein Turnier = genau ein Wettkampf. Liga-Wettkämpfe und Vereinsmeisterschaften sind ebenfalls
Turniere (`kind`). Das Sportjahr (`sport_year`) und die Eingangsvoraussetzungen folgen, sobald die
Stammdaten bzw. die Anmeldung umgesetzt sind.
"""
import uuid

from django.conf import settings
from django.db import models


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
    registration_deadline = models.DateTimeField()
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

    def delete_announcement(self) -> None:
        if self.announcement_pdf:
            self.announcement_pdf.delete(save=False)
        self.announcement_pdf = None
        self.announcement_filename = ''
        self.extraction = None
