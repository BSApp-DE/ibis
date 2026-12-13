from pydantic import BaseModel


class FederationSchema(BaseModel):
    id: int
    code: str
    name: str
    member_no_pattern: str
    member_no_hint: str
    is_default: bool


class DisciplineSchema(BaseModel):
    id: int
    code: str
    name: str


class AgeClassSchema(BaseModel):
    id: int
    code: str
    name: str
    min_age: int
    max_age: int | None
    is_youth: bool
    # Jahrgänge für das angefragte Sportjahr; None = offen („und älter“/„und jünger“)
    birth_year_from: int | None
    birth_year_to: int | None
    birth_years_label: str


class CompetitionClassSchema(BaseModel):
    id: int
    number: int
    name: str
    discipline_code: str
    discipline_name: str
    age_class_code: str
    age_class_name: str
    gender: str  # 'M', 'W' oder '' = gemeinsame Wertung
    birth_year_from: int | None
    birth_year_to: int | None
    birth_years_label: str
    # Nur mit `competition_type`: Entfernung · Auflage bzw. Pflock; „wie 12“ bei zusammengelegten Klassen
    setup_label: str = ''


class SportYearSchema(BaseModel):
    sport_year: int
    starts_on: str
    ends_on: str
