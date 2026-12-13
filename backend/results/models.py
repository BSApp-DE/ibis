"""Ergebnisse (docs/projekt/01, 3.5; 02a, 3.5). Der Platz wird nicht gespeichert, sondern berechnet (`ranking.py`)."""
from django.conf import settings
from django.db import models
from django.db.models import Q

from registrations.models import Registration


class Result(models.Model):
    class Status(models.TextChoices):
        OK = 'OK', 'OK'
        NICHT_ANGETRETEN = 'NICHT_ANGETRETEN', 'Nicht angetreten'
        DISQUALIFIZIERT = 'DISQUALIFIZIERT', 'Disqualifiziert'

    registration = models.OneToOneField(Registration, on_delete=models.CASCADE, related_name='result')
    # Punkte als Zahl, Zeit in Sekunden (Typ und Bezeichnung stehen am Turnier)
    value_1 = models.PositiveIntegerField(null=True, blank=True)
    value_2 = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OK)
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(status='OK') | Q(value_1__isnull=False), name='result_ok_needs_value',
            ),
        ]
        verbose_name = 'Ergebnis'
        verbose_name_plural = 'Ergebnisse'

    def __str__(self):
        return f'{self.registration}: {self.value_1 if self.status == self.Status.OK else self.get_status_display()}'
