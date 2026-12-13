import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class LoginRequestSchema(BaseModel):
    email: str = Field(max_length=254)
    # Zielseite nach dem Einlösen (nur erlaubte Pfade, siehe api.safe_next)
    next: str | None = Field(default=None, max_length=100)


class VerifySchema(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class RegistrantTokenSchema(BaseModel):
    access: str
    expires_at: int
    email: str


class RegistrantSchema(BaseModel):
    id: int
    email: str


class MessageSchema(BaseModel):
    detail: str


class ArcherInSchema(BaseModel):
    federation_id: int
    member_no: str = Field(min_length=1, max_length=40)
    last_name: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    birth_year: int
    gender: str
    club_name: str = Field(default='', max_length=200)
    promotion_target: str = ''


class ArcherUpdateSchema(BaseModel):
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    birth_year: int | None = None
    gender: str | None = None
    club_name: str | None = Field(default=None, max_length=200)
    promotion_target: str | None = None


class ArcherSchema(BaseModel):
    id: int  # ArcherContact-ID („Meine Schützen“)
    archer_id: int
    federation_id: int
    federation_code: str
    member_no: str
    last_name: str
    first_name: str
    birth_year: int
    gender: str
    club_name: str
    promotion_target: str


class ClassOptionSchema(BaseModel):
    """Wählbare Klasse: WSV-Klasse (`custom_class_id` None) oder eigene Klasse des Turniers."""
    custom_class_id: int | None
    label: str
    setup_label: str
    forwarding_allowed: bool


class ClassPreviewSchema(BaseModel):
    discipline_id: int
    age_class: str | None
    competition_class_id: int | None
    competition_class_number: int | None
    competition_class_name: str | None
    is_promoted: bool
    promotion_obsolete: bool
    already_registered: bool
    class_group: str | None  # JUGEND / ERWACHSENE (Gebühr)
    options: list[ClassOptionSchema]  # leer bei vorhandener Klasse = im Turnier nicht ausgeschrieben


class StartFields(BaseModel):
    discipline_id: int
    forwarding_requested: bool = False
    publication_consent: bool
    affiliation_id: int | None = None  # Pflicht, wenn das Turnier Zugehörigkeiten für die Gebühr hat
    custom_class_id: int | None = None  # gewählte eigene Klasse; None = ermittelte WSV-Klasse


class CreateRegistrationSchema(StartFields):
    archer_id: int  # ArcherContact-ID


class EntrySchema(StartFields):
    """Nachmeldung durch den Sportleiter; E-Mail des Melders ist optional (leer = keine Mails)."""
    archer: ArcherInSchema
    email: str = Field(default='', max_length=254)


class RejectDocumentSchema(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


class _RequirementFields(BaseModel):
    """Stand der Eingangsvoraussetzungen (01, 3.3.2)."""
    reference: str  # Anmeldenummer, z. B. A-0042
    confirmed_at: datetime.datetime | None  # finale Bestätigung; None = vorläufig
    rejection_reason: str
    open_items: list[str]  # DOKUMENT_FEHLT, DOKUMENT_OFFEN, DOKUMENT_ABGELEHNT, ZAHLUNG_OFFEN
    requires_document: bool
    requires_fee: bool
    requires_payment: bool  # Überweisung ist für diese Anmeldung Voraussetzung (Gebühr > 0)
    fee_on_site: bool
    fee_amount: Decimal | None
    affiliation_name: str
    payment_purpose: str
    payment_confirmed_at: datetime.datetime | None
    has_document: bool
    document_filename: str
    document_content_type: str
    document_status: str
    document_reject_reason: str


class RegistrationSchema(_RequirementFields):
    id: int
    tournament_id: int
    tournament_title: str
    tournament_date_from: datetime.date
    tournament_location: str
    registration_deadline: datetime.date
    last_name: str
    first_name: str
    birth_year: int
    gender: str
    club_name: str
    discipline_name: str
    competition_class_number: int
    competition_class_name: str
    custom_class_name: str | None  # gewählte eigene Klasse (Wahlklasse), sonst None
    is_promoted: bool
    forwarding_requested: bool
    status: str
    created_at: datetime.datetime
    cancelled_at: datetime.datetime | None
    can_cancel: bool
    has_results: bool  # Ergebnisse freigegeben
    can_upload: bool


class ParticipantSchema(_RequirementFields):
    """Teilnehmerliste für den Sportleiter."""
    id: int
    last_name: str
    first_name: str
    birth_year: int
    gender: str
    club_name: str
    federation_code: str
    member_no: str
    discipline_name: str
    competition_class_number: int
    competition_class_name: str
    custom_class_name: str | None  # gewählte eigene Klasse (Wahlklasse), sonst None
    is_promoted: bool
    forwarding_requested: bool
    status: str
    registrant_email: str | None
    created_at: datetime.datetime
    data_mismatch: bool
    possible_duplicate: bool
    age_class_name: str
    # Entfernung und Auflage (Halle/Freien) bzw. Pflock (Feld/3D) laut WSV-Tabelle; leer = keine Angabe
    distance_label: str
    face: str
    peg: str
    merged_into: int | None
    group: str
    needs_review: bool
    can_reject_document: bool


class PublicTournamentSchema(BaseModel):
    id: int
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
    registration_open: bool
    has_results: bool  # Ergebnisse freigegeben
    forwarding_enabled: bool
    forwarding_target: str
    allow_multiple_starts: bool
    requires_document: bool
    document_hint: str
    fee_enabled: bool
    fee_on_site: bool
    affiliations: list[dict]  # [{id, name}]
    fees: list[dict]  # [{class_group, affiliation_id, amount}]
