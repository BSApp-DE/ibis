"""Melder, Schützen und Anmeldungen (docs/projekt/02a-datenmodell.md, 3.4).

- `Registrant` = Melder, nur über die E-Mail identifiziert (kein Django-User, Login per Link).
- `Archer` = Schütze, eindeutig über (Landesverband, Mitgliedsnummer). Die Daten stammen vom ersten Melder.
- `ArcherContact` = Eintrag in „Meine Schützen“ eines Melders mit **seinen eigenen Angaben**. Ein zweiter Melder
  sieht so nie die gespeicherten Daten eines anderen (Datenschutz); Abweichungen werden nur dem Sportleiter angezeigt.
- `Registration` = ein Start (Schütze + Disziplin + Klasse in einem Turnier) mit Snapshot der Angaben.
"""
import hashlib
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from masterdata.models import CompetitionClass, Discipline, Federation, Gender


class Registrant(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_login_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Melder'
        verbose_name_plural = 'Melder'

    def __str__(self):
        return self.email


class MagicLinkToken(models.Model):
    LIFETIME = timedelta(minutes=30)

    registrant = models.ForeignKey(Registrant, on_delete=models.CASCADE, related_name='login_tokens')
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    request_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        verbose_name = 'Anmeldelink'
        verbose_name_plural = 'Anmeldelinks'

    @staticmethod
    def hash(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    @classmethod
    def issue(cls, registrant: Registrant, ip: str | None) -> str:
        """Erzeugt ein Token und speichert nur dessen Hash. Rückgabe: das Klartext-Token für den Link."""
        token = secrets.token_urlsafe(32)
        cls.objects.create(
            registrant=registrant, token_hash=cls.hash(token),
            expires_at=timezone.now() + cls.LIFETIME, request_ip=ip,
        )
        return token


class Archer(models.Model):
    class PromotionTarget(models.TextChoices):
        HERREN_DAMEN = 'HERREN_DAMEN', 'Herren/Damen'
        MASTER = 'MASTER', 'Master'

    federation = models.ForeignKey(Federation, on_delete=models.PROTECT, related_name='archers')
    member_no = models.CharField(max_length=20)
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    birth_year = models.PositiveSmallIntegerField()
    gender = models.CharField(max_length=1, choices=Gender.choices)
    club_name = models.CharField(max_length=200, blank=True, default='')
    # Höhermeldung (01b): gilt für alle Disziplinen und Wettkämpfe, bis auf Widerruf
    promotion_target = models.CharField(max_length=20, choices=PromotionTarget.choices, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['federation', 'member_no'], name='uniq_archer_member_no')]
        verbose_name = 'Schütze'
        verbose_name_plural = 'Schützen'

    def __str__(self):
        return f'{self.last_name}, {self.first_name} ({self.federation.code} {self.member_no})'


class ArcherContact(models.Model):
    """„Meine Schützen“: Angaben, wie der Melder sie eingegeben hat."""

    registrant = models.ForeignKey(Registrant, on_delete=models.CASCADE, related_name='contacts')
    archer = models.ForeignKey(Archer, on_delete=models.CASCADE, related_name='contacts')
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    birth_year = models.PositiveSmallIntegerField()
    gender = models.CharField(max_length=1, choices=Gender.choices)
    club_name = models.CharField(max_length=200, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['registrant', 'archer'], name='uniq_contact')]
        ordering = ['last_name', 'first_name']
        verbose_name = 'Meine Schützen (Eintrag)'
        verbose_name_plural = 'Meine Schützen (Einträge)'

    def matches_archer(self) -> bool:
        a = self.archer
        return (
            self.last_name.strip().casefold() == a.last_name.strip().casefold()
            and self.first_name.strip().casefold() == a.first_name.strip().casefold()
            and self.birth_year == a.birth_year
        )


def document_upload_to(instance, filename: str) -> str:
    # Zufälliger Name; Endung aus dem geprüften Format (nie vom Client)
    ext = '.pdf' if filename.lower().endswith('.pdf') else '.jpg'
    return f'documents/{uuid.uuid4().hex}{ext}'


class Registration(models.Model):
    """Ein Start. Ohne Eingangsvoraussetzungen sofort bestätigt (`confirmed_at`), sonst vorläufig bis Dokument
    akzeptiert und/oder Zahlung bestätigt sind (01, 3.3.2)."""

    class Status(models.TextChoices):
        AKTIV = 'AKTIV', 'Aktiv'
        STORNIERT = 'STORNIERT', 'Storniert'
        ABGELEHNT = 'ABGELEHNT', 'Abgelehnt'  # zum Meldeschluss (Dokument fehlt/abgelehnt oder Gebühr offen)

    class DocumentStatus(models.TextChoices):
        OFFEN = 'OFFEN', 'offen'
        AKZEPTIERT = 'AKZEPTIERT', 'akzeptiert'
        ABGELEHNT = 'ABGELEHNT', 'abgelehnt'

    tournament = models.ForeignKey('tournaments.Tournament', on_delete=models.CASCADE, related_name='registrations')
    archer = models.ForeignKey(Archer, on_delete=models.PROTECT, related_name='registrations')
    discipline = models.ForeignKey(Discipline, on_delete=models.PROTECT)
    competition_class = models.ForeignKey(CompetitionClass, on_delete=models.PROTECT)  # ermittelte WSV-Klasse
    # Gewählte eigene Klasse des Turniers (Wahlklasse auf Basis von `competition_class`), sonst leer
    custom_class = models.ForeignKey(
        'tournaments.TournamentClass', null=True, blank=True, on_delete=models.PROTECT, related_name='registrations',
    )
    is_promoted = models.BooleanField(default=False)
    forwarding_requested = models.BooleanField(default=False)

    snapshot_last_name = models.CharField(max_length=100)
    snapshot_first_name = models.CharField(max_length=100)
    snapshot_birth_year = models.PositiveSmallIntegerField()
    snapshot_gender = models.CharField(max_length=1, choices=Gender.choices)
    snapshot_club_name = models.CharField(max_length=200, blank=True, default='')

    registered_by = models.ForeignKey(Registrant, null=True, blank=True, on_delete=models.SET_NULL, related_name='registrations')
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    publication_consent_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AKTIV)
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    # Anmeldenummer je Turnier (für den Verwendungszweck)
    reference_no = models.PositiveIntegerField()
    # Finale Bestätigung (alle Voraussetzungen erfüllt bzw. keine gefordert)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=300, blank=True, default='')

    # Gebühr (Snapshot zum Zeitpunkt der Anmeldung)
    affiliation = models.ForeignKey(
        'tournaments.TournamentAffiliation', null=True, blank=True, on_delete=models.SET_NULL, related_name='+'
    )
    affiliation_name = models.CharField(max_length=60, blank=True, default='')
    fee_amount = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    payment_confirmed_at = models.DateTimeField(null=True, blank=True)
    payment_confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+'
    )

    # Dokument (Schießzettel als Bild oder PDF); nur das aktuelle wird aufbewahrt
    document = models.FileField(upload_to=document_upload_to, null=True, blank=True)
    document_filename = models.CharField(max_length=255, blank=True, default='')
    document_uploaded_at = models.DateTimeField(null=True, blank=True)
    document_status = models.CharField(max_length=20, choices=DocumentStatus.choices, blank=True, default='')
    document_reject_reason = models.CharField(max_length=300, blank=True, default='')
    document_checked_at = models.DateTimeField(null=True, blank=True)
    document_checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+'
    )

    class Meta:
        ordering = ['competition_class__number', 'snapshot_last_name', 'snapshot_first_name']
        constraints = [
            # Dublette (Fall C): gleiche Person + gleiche Disziplin im selben Turnier
            models.UniqueConstraint(
                fields=['tournament', 'archer', 'discipline'], condition=Q(status='AKTIV'),
                name='uniq_active_start',
            ),
            models.UniqueConstraint(fields=['tournament', 'reference_no'], name='uniq_reference_no'),
        ]
        verbose_name = 'Anmeldung'
        verbose_name_plural = 'Anmeldungen'

    def __str__(self):
        return f'{self.snapshot_last_name}, {self.snapshot_first_name} – {self.competition_class}'

    @property
    def reference(self) -> str:
        return f'A-{self.reference_no:04d}'

    @property
    def document_required(self) -> bool:
        """Schießzettel ist Voraussetzung. Nachmeldungen des Sportleiters haben keine Eingangsvoraussetzungen."""
        return self.tournament.requires_document and self.entered_by_id is None

    @property
    def payment_required(self) -> bool:
        """Überweisung ist Voraussetzung: Gebühr als Voraussetzung am Turnier und Betrag > 0 (0 € z. B. für Vereinsmitglieder)."""
        return self.entered_by_id is None and self.tournament.requires_fee and bool(self.fee_amount) and self.fee_amount > 0

    @property
    def payment_purpose(self) -> str:
        """Verwendungszweck: Turnierbezeichnung + Anmeldenummer (keine Bankdaten im System)."""
        return f'{self.tournament.title[:60]} – {self.reference}'

    def delete_document(self) -> None:
        if self.document:
            self.document.delete(save=False)
        self.document = None
        self.document_filename = ''
        self.document_uploaded_at = None
        self.document_status = ''
        self.document_reject_reason = ''
        self.document_checked_at = None
        self.document_checked_by = None


class MailText(models.Model):
    """Angepasster Mailtext (Betreff, Einleitung, Schlusstext) eines Vereins oder eines Turniers.

    Genau eines von `verein`/`tournament` ist gesetzt. Fehlt ein Eintrag, gilt der Vereinstext bzw. der Standard
    (`mail_texts.KINDS`).
    """

    class Kind(models.TextChoices):
        EINGANG_BESTAETIGT = 'EINGANG_BESTAETIGT', 'Eingang, sofort bestätigt'
        EINGANG_VORLAEUFIG = 'EINGANG_VORLAEUFIG', 'Eingang, vorläufig'
        BESTAETIGT = 'BESTAETIGT', 'Finale Bestätigung'
        DOKUMENT_ABGELEHNT = 'DOKUMENT_ABGELEHNT', 'Schießzettel abgelehnt'
        ABGELEHNT = 'ABGELEHNT', 'Anmeldung abgelehnt'
        STORNIERT = 'STORNIERT', 'Storno durch den Ausrichter'

    verein = models.ForeignKey(
        'vereinsverwaltung.Verein', null=True, blank=True, on_delete=models.CASCADE, related_name='mail_texts',
    )
    tournament = models.ForeignKey(
        'tournaments.Tournament', null=True, blank=True, on_delete=models.CASCADE, related_name='mail_texts',
    )
    kind = models.CharField(max_length=30, choices=Kind.choices)
    subject = models.CharField(max_length=200)
    intro = models.TextField(blank=True, default='')
    outro = models.TextField(blank=True, default='')
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(verein__isnull=False, tournament__isnull=True) | Q(verein__isnull=True, tournament__isnull=False),
                name='mail_text_one_owner',
            ),
            models.UniqueConstraint(fields=['verein', 'kind'], condition=Q(verein__isnull=False), name='uniq_mail_text_verein'),
            models.UniqueConstraint(
                fields=['tournament', 'kind'], condition=Q(tournament__isnull=False), name='uniq_mail_text_tournament',
            ),
        ]
        verbose_name = 'Mailtext'
        verbose_name_plural = 'Mailtexte'
