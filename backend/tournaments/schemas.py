import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from masterdata.models import sport_year_for

from .models import Tournament

Kind = Tournament.Kind
CompetitionType = Tournament.CompetitionType
ValueType = Tournament.ValueType
Status = Tournament.Status

# Über die Maske wählbar; ERGEBNISSE_FREIGEGEBEN setzt später die Ergebniserfassung.
EDITABLE_STATUS = {Status.ENTWURF, Status.VEROEFFENTLICHT, Status.ABGESAGT}


class FeeSchema(BaseModel):
    class_group: str  # JUGEND / ERWACHSENE
    affiliation: str | None = None  # Name der Zugehörigkeit, None = ohne
    amount: Decimal = Field(ge=0, le=9999, decimal_places=2)


class CustomClassSchema(BaseModel):
    """Eigene Klasse (Wahlklasse auf Basis von WSV-Klassen). `id` = vorhandene Klasse des Turniers ändern."""

    id: int | None = None
    name: str = Field(min_length=1, max_length=100)
    base_class_ids: list[int] = Field(min_length=1, max_length=300)
    distance_label: str = Field(default='', max_length=20)
    face: str = Field(default='', max_length=20)
    peg: str = Field(default='', max_length=10)
    forwarding_allowed: bool = False


class CustomClassOutSchema(CustomClassSchema):
    id: int
    registration_count: int


class ClassTemplateSchema(BaseModel):
    id: int
    name: str
    base_class_ids: list[int]
    distance_label: str
    face: str
    peg: str
    forwarding_allowed: bool
    updated_at: datetime.datetime


class TournamentSchema(BaseModel):
    id: int
    verein_id: int
    verein_name: str
    title: str
    kind: str
    competition_type: str
    date_from: datetime.date
    date_to: datetime.date
    sport_year: int
    registration_deadline: datetime.date
    location: str
    has_announcement: bool
    is_public: bool
    announcement_filename: str
    extraction: dict | None = None
    forwarding_enabled: bool
    forwarding_target: str
    allow_multiple_starts: bool
    requires_document: bool
    document_hint: str
    fee_enabled: bool
    fee_on_site: bool
    affiliations: list[str]
    fees: list[FeeSchema]
    excluded_class_ids: list[int]
    custom_classes: list[CustomClassOutSchema]
    registration_count: int  # aktive Anmeldungen
    value1_label: str
    value1_type: str
    value2_enabled: bool
    value2_label: str
    value2_type: str
    status: str
    created_at: datetime.datetime
    updated_at: datetime.datetime


class TournamentListSchema(BaseModel):
    id: int
    verein_id: int
    verein_name: str
    title: str
    kind: str
    competition_type: str
    date_from: datetime.date
    date_to: datetime.date
    sport_year: int
    registration_deadline: datetime.date
    location: str
    has_announcement: bool
    is_public: bool
    status: str


class _TournamentFields(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    kind: Kind = Kind.TURNIER
    competition_type: CompetitionType
    date_from: datetime.date
    date_to: datetime.date | None = None
    # Leer = aus date_from berechnet
    sport_year: int | None = None
    # Ohne Zeitzone = Ortszeit (Europe/Berlin)
    registration_deadline: datetime.date
    location: str = Field(min_length=1, max_length=1000)
    is_public: bool = True
    forwarding_enabled: bool = False
    forwarding_target: str = Field(default='', max_length=100)
    allow_multiple_starts: bool = False
    requires_document: bool = False
    document_hint: str = Field(default='', max_length=300)
    fee_enabled: bool = False
    fee_on_site: bool = False
    affiliations: list[str] = Field(default=[], max_length=10)
    fees: list[FeeSchema] = Field(default=[], max_length=30)
    excluded_class_ids: list[int] = Field(default=[], max_length=500)
    custom_classes: list[CustomClassSchema] = Field(default=[], max_length=30)
    value1_label: str = Field(default='Ringe', min_length=1, max_length=30)
    value1_type: ValueType = ValueType.POINTS
    value2_enabled: bool = False
    value2_label: str = Field(default='', max_length=30)
    value2_type: ValueType | None = None


class CreateTournamentSchema(_TournamentFields):
    verein_id: int


class UpdateTournamentSchema(BaseModel):
    """Alle Felder optional; geprüft wird das zusammengeführte Ergebnis im API-Code."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    kind: Kind | None = None
    competition_type: CompetitionType | None = None
    date_from: datetime.date | None = None
    date_to: datetime.date | None = None
    sport_year: int | None = None
    registration_deadline: datetime.date | None = None
    location: str | None = Field(default=None, min_length=1, max_length=1000)
    is_public: bool | None = None
    forwarding_enabled: bool | None = None
    forwarding_target: str | None = Field(default=None, max_length=100)
    allow_multiple_starts: bool | None = None
    requires_document: bool | None = None
    document_hint: str | None = Field(default=None, max_length=300)
    fee_enabled: bool | None = None
    fee_on_site: bool | None = None
    affiliations: list[str] | None = Field(default=None, max_length=10)
    fees: list[FeeSchema] | None = Field(default=None, max_length=30)
    excluded_class_ids: list[int] | None = Field(default=None, max_length=500)
    custom_classes: list[CustomClassSchema] | None = Field(default=None, max_length=30)
    value1_label: str | None = Field(default=None, min_length=1, max_length=30)
    value1_type: ValueType | None = None
    value2_enabled: bool | None = None
    value2_label: str | None = Field(default=None, max_length=30)
    value2_type: ValueType | None = None
    status: Status | None = None


def validate_tournament(t) -> None:
    """Fachliche Prüfung, für Anlegen und (nach dem Zusammenführen) für Ändern."""
    date_to = t.date_to or t.date_from
    if date_to < t.date_from:
        raise ValueError('Das Enddatum liegt vor dem Beginn.')
    if t.registration_deadline > date_to:
        raise ValueError('Der Meldeschluss liegt nach dem Turnier.')
    expected = sport_year_for(t.date_from)
    if t.sport_year is not None and abs(t.sport_year - expected) > 1:
        raise ValueError(
            f'Das Sportjahr darf höchstens ein Jahr vom Termin abweichen (berechnet: {expected}).'
        )
    if t.value2_enabled and not (t.value2_label and t.value2_type):
        raise ValueError('Für den zweiten Wert Bezeichnung und Typ angeben.')


class ExtractionSchema(BaseModel):
    """Vorschlag aus der Ausschreibungs-PDF (nichts wird gespeichert)."""

    title: str | None = None
    kind: str
    competition_type: str | None = None
    date_from: datetime.date | None = None
    date_to: datetime.date | None = None
    registration_deadline: datetime.date | None = None
    location: str | None = None
    additional_dates: list[datetime.date] = []
    sources: dict[str, str] = {}
    warnings: list[str] = []
    has_text: bool
