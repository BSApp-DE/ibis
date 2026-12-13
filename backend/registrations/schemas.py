import datetime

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


class ClassPreviewSchema(BaseModel):
    discipline_id: int
    age_class: str | None
    competition_class_id: int | None
    competition_class_number: int | None
    competition_class_name: str | None
    is_promoted: bool
    promotion_obsolete: bool
    already_registered: bool


class CreateRegistrationSchema(BaseModel):
    archer_id: int  # ArcherContact-ID
    discipline_id: int
    forwarding_requested: bool = False
    publication_consent: bool


class RegistrationSchema(BaseModel):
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
    is_promoted: bool
    forwarding_requested: bool
    status: str
    created_at: datetime.datetime
    cancelled_at: datetime.datetime | None
    can_cancel: bool


class ParticipantSchema(BaseModel):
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
    forwarding_enabled: bool
    forwarding_target: str
    allow_multiple_starts: bool
