import datetime

from pydantic import BaseModel, Field

MAX_VALUE = 999_999  # Punkte bzw. Sekunden (über 270 Stunden)


class ResultInSchema(BaseModel):
    """Ein Ergebnis; `status` leer = Ergebnis wieder entfernen (offen)."""
    registration_id: int
    status: str = ''
    value_1: int | None = Field(default=None, ge=0, le=MAX_VALUE)
    value_2: int | None = Field(default=None, ge=0, le=MAX_VALUE)


class SaveResultsSchema(BaseModel):
    results: list[ResultInSchema] = Field(min_length=1, max_length=2000)


class PublicResultRowSchema(BaseModel):
    """Öffentlich: keine Mitgliedsnummer, kein Jahrgang, keine E-Mail (01, 3.6)."""
    rank: int | None
    last_name: str
    first_name: str
    club_name: str
    class_label: str
    status: str
    value_1: int | None
    value_2: int | None


class RankingGroupSchema(BaseModel):
    title: str
    rows: list[PublicResultRowSchema]


class PublicResultsSchema(BaseModel):
    id: int
    title: str
    verein_name: str
    competition_type: str
    date_from: datetime.date
    date_to: datetime.date
    location: str
    value1_label: str
    value1_type: str
    value2_enabled: bool
    value2_label: str
    value2_type: str
    groups: list[RankingGroupSchema]


class ResultRowSchema(BaseModel):
    registration_id: int
    reference: str
    last_name: str
    first_name: str
    club_name: str
    class_label: str
    group_title: str
    forwarding_requested: bool
    has_document: bool
    document_content_type: str
    status: str  # leer = noch offen
    value_1: int | None
    value_2: int | None
    rank: int | None


class ResultsSchema(PublicResultsSchema):
    """Erfassung durch den Sportleiter."""
    tournament_status: str
    editable: bool
    deadline_passed: bool
    registration_deadline: datetime.date
    forwarding_enabled: bool
    forwarding_count: int
    open_count: int
    rows: list[ResultRowSchema]


class PublicResultListSchema(BaseModel):
    id: int
    title: str
    verein_name: str
    kind: str
    competition_type: str
    date_from: datetime.date
    date_to: datetime.date
    location: str
