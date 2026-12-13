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


class TableCellSchema(BaseModel):
    """Eine Zelle der WSV-Tabelle: Klasse × Wettkampf."""
    championship: str
    arrows: str
    distance_label: str
    face: str
    face_option: str
    peg: str
    team: str
    merged_into: str  # „b10/11“ ohne „b“: „10/11“


class TableRowSchema(BaseModel):
    numbers: list[int]  # zwei Nummern bei gleich behandeltem m/w-Paar („24/25 Schüler C m+w“)
    label: str
    birth_years_label: str
    cells: dict[str, TableCellSchema]  # Schlüssel: Wettkampf (WA_FREIEN, HALLE, FELD, 3D)


class TableDisciplineSchema(BaseModel):
    code: str
    name: str
    rules: dict[str, str]  # Regelwerksverweis je Wettkampf, z. B. „6.10.“
    rows: list[TableRowSchema]


class ClassTableSchema(BaseModel):
    sport_year: int
    starts_on: str
    disciplines: list[TableDisciplineSchema]


class SportYearSchema(BaseModel):
    sport_year: int
    starts_on: str
    ends_on: str
