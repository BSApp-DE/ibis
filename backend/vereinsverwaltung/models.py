"""Vereine, Regionen und Einladungen (übernommen aus Bennu, vereinsverwaltung).

Ein Verein hängt immer an der untersten Region einer Hierarchie (z. B. DSB → WSV → Bezirk).
Seine Kennung (`identifier`) setzt sich aus dem vollen Regionskürzel und der Vereinsnummer
zusammen. Sportleiter sind über `Verein.mitarbeiter` dem Verein zugeordnet und tragen die
globale Gruppe „Sportleiter“ (Diskriminator-Permission `vereinsverwaltung.manage_own_verein`).
"""
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Region(models.Model):
    region_name = models.CharField(max_length=200)
    region_kuerzel = models.CharField(max_length=10)
    region_typ = models.CharField(max_length=50)
    region_uebergeordnet = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='subregionen'
    )

    class Meta:
        ordering = ['region_name']
        verbose_name = 'Region'
        verbose_name_plural = 'Regionen'

    def __str__(self):
        return self.region_name

    def get_volles_kuerzel(self) -> str:
        """Vollständiges hierarchisches Kürzel, z. B. 'DWTST' für Stuttgart unter Württemberg unter DSB."""
        parts = [self.region_kuerzel]
        current = self
        seen = {self.pk}
        while current.region_uebergeordnet_id is not None and current.region_uebergeordnet_id not in seen:
            current = Region.objects.get(pk=current.region_uebergeordnet_id)
            seen.add(current.pk)
            parts.append(current.region_kuerzel)
        return ''.join(reversed(parts))


class Verein(models.Model):
    name = models.CharField(max_length=50)
    identifier = models.CharField(max_length=20, unique=True)
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name='vereine')
    website = models.URLField(blank=True, default='')
    description = models.TextField(blank=True, default='')
    email = models.EmailField(blank=True, default='')
    gegruendet = models.SmallIntegerField(null=True, blank=True)
    logo = models.ImageField(upload_to='verein_logos/', null=True, blank=True)
    mitarbeiter = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='zugeordnete_vereine',
    )

    class Meta:
        ordering = ['name']
        verbose_name = 'Verein'
        verbose_name_plural = 'Vereine'
        permissions = [('manage_own_verein', 'Kann eigenen Verein verwalten (Sportleiter)')]

    def __str__(self):
        return self.name


class VereinsEinladung(models.Model):
    ROLLE_CHOICES = [('Sportleiter', 'Sportleiter')]
    ABLAUF_TAGE = 7

    verein = models.ForeignKey(Verein, on_delete=models.CASCADE, related_name='einladungen')
    email = models.EmailField()
    rolle = models.CharField(max_length=50, choices=ROLLE_CHOICES, default='Sportleiter')
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    eingeladen_von = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name='versendete_einladungen',
    )
    erstellt_am = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['verein', 'email']]
        verbose_name = 'Vereinseinladung'
        verbose_name_plural = 'Vereinseinladungen'

    def ist_abgelaufen(self) -> bool:
        return timezone.now() > self.erstellt_am + timedelta(days=self.ABLAUF_TAGE)

    def __str__(self):
        return f'{self.email} → {self.verein.name} ({self.rolle})'
