import datetime

import nh3
from pydantic import BaseModel, Field, field_validator

_ALLOWED_HTML_TAGS = {'p', 'br', 'strong', 'em', 'h2', 'h3', 'ul', 'ol', 'li'}


def _sanitize_html(v: str | None) -> str | None:
    if not v:
        return v
    return nh3.clean(v, tags=_ALLOWED_HTML_TAGS)


def _validate_founded(v: int | None) -> int | None:
    if v is not None and not (1000 <= v <= 2100):
        raise ValueError('Gründungsjahr muss zwischen 1000 und 2100 liegen')
    return v


class RegionSchema(BaseModel):
    id: int
    region_name: str
    region_abbreviation: str
    region_full_abbreviation: str
    region_type: str
    region_parent_id: int | None = None


class PublicRegionSchema(BaseModel):
    id: int
    name: str
    abbreviation: str
    full_abbreviation: str
    type: str
    parent_id: int | None = None


class VereinSchema(BaseModel):
    id: int
    name: str
    identifier: str
    region_id: int
    region_name: str
    region_full_abbreviation: str
    website: str = ''
    description: str = ''
    email: str = ''
    founded: int | None = None
    logo_url: str | None = None


class CreateVereinSchema(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    identifier: str = Field(min_length=1, max_length=20)
    region_id: int
    website: str = ''
    description: str = ''
    email: str = ''
    founded: int | None = None

    @field_validator('description', mode='before')
    @classmethod
    def sanitize_description(cls, v: str | None) -> str | None:
        return _sanitize_html(v)

    @field_validator('founded')
    @classmethod
    def validate_founded(cls, v: int | None) -> int | None:
        return _validate_founded(v)


class UpdateVereinSchema(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    identifier: str | None = Field(default=None, min_length=1, max_length=20)
    region_id: int | None = None
    website: str | None = None
    description: str | None = None
    email: str | None = None
    founded: int | None = None

    @field_validator('description', mode='before')
    @classmethod
    def sanitize_description(cls, v: str | None) -> str | None:
        return _sanitize_html(v)

    @field_validator('founded')
    @classmethod
    def validate_founded(cls, v: int | None) -> int | None:
        return _validate_founded(v)


class EinladungSchema(BaseModel):
    email: str
    role: str = 'Sportleiter'

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: str) -> str:
        from django.core.exceptions import ValidationError
        from django.core.validators import validate_email as django_validate_email

        # Kein strip() vor der Prüfung: Django lehnt führende/nachfolgende Leerzeichen selbst ab.
        try:
            django_validate_email(v)
        except ValidationError:
            raise ValueError('Ungültige E-Mail-Adresse')
        return v


class EinladungResultSchema(BaseModel):
    status: str  # 'zugeordnet' | 'eingeladen'
    message: str


class VereinsEinladungSchema(BaseModel):
    id: int
    email: str
    role: str
    created_at: datetime.datetime


class VereinBenutzerSchema(BaseModel):
    id: int
    username: str
    email: str
    groups: list[str]
