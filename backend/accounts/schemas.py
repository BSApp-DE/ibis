import re

from pydantic import BaseModel, Field, field_validator, model_validator

# Deckt sich mit Djangos UnicodeUsernameValidator. ORM-Validatoren greifen bei create_user()
# nicht, deshalb hier explizit erzwungen (u. a. keine Leerzeichen).
_USERNAME_RE = re.compile(r'^[\w.@+-]+$')
_VEREIN_NUMMER_RE = re.compile(r'[A-Z0-9]{1,20}')


def _validate_username(v: str) -> str:
    if not _USERNAME_RE.match(v):
        raise ValueError(
            'Benutzername darf nur Buchstaben, Ziffern und @/./+/-/_ enthalten (keine Leerzeichen).'
        )
    return v


class UpdateProfileSchema(BaseModel):
    email: str | None = None


class ChangePasswordSchema(BaseModel):
    current_password: str
    new_password: str
    new_password_confirm: str

    @model_validator(mode='after')
    def passwords_match(self) -> 'ChangePasswordSchema':
        if self.new_password != self.new_password_confirm:
            raise ValueError('Passwords do not match')
        return self


class PasswordResetRequestSchema(BaseModel):
    identifier: str = Field(min_length=1, max_length=254)  # Benutzername oder E-Mail


class PasswordResetConfirmSchema(BaseModel):
    uid: str = Field(max_length=50)
    token: str = Field(max_length=100)
    password: str = Field(max_length=200)
    password_confirm: str

    @model_validator(mode='after')
    def passwords_match(self) -> 'PasswordResetConfirmSchema':
        if self.password != self.password_confirm:
            raise ValueError('Passwords do not match')
        return self


class DetailSchema(BaseModel):
    detail: str


class CaptchaChallengeSchema(BaseModel):
    enabled: bool
    salt: str = ''
    difficulty: int = 0
    issued_at: int = 0
    expires_at: int = 0
    signature: str = ''


class CaptchaSolutionSchema(BaseModel):
    salt: str
    difficulty: int
    issued_at: int
    expires_at: int
    signature: str
    nonce: str


class RegisterSchema(BaseModel):
    """Selbstregistrierung als Sportleiter: legt den eigenen Verein mit an (aus Bennu)."""
    username: str
    email: str
    password: str
    password_confirm: str
    club_name: str
    club_number: str
    region_id: int
    # Bewusst optional: Prüfung im Handler (403 bei abgeschalteter Registrierung gewinnt).
    captcha: CaptchaSolutionSchema | None = None
    website: str | None = None  # Honeypot, muss leer bleiben

    @field_validator('username')
    @classmethod
    def username_valid(cls, v: str) -> str:
        return _validate_username(v)

    @field_validator('club_name')
    @classmethod
    def club_name_valid(cls, v: str) -> str:
        v = v.strip()
        if not 1 <= len(v) <= 50:
            raise ValueError('Vereinsname muss 1 bis 50 Zeichen lang sein.')
        return v

    @field_validator('club_number')
    @classmethod
    def club_number_valid(cls, v: str) -> str:
        # .upper() normalisiert, damit die Duplikatprüfung der Vereinskennung konsistent greift.
        v = v.strip().upper()
        if not _VEREIN_NUMMER_RE.fullmatch(v):
            raise ValueError(
                'Die Vereinsnummer darf nur Großbuchstaben und Ziffern enthalten (max. 20 Zeichen).'
            )
        return v

    @model_validator(mode='after')
    def passwords_match(self) -> 'RegisterSchema':
        if self.password != self.password_confirm:
            raise ValueError('Passwords do not match')
        return self


class EinladungInfoSchema(BaseModel):
    email: str
    club_name: str
    role: str


class EinladungRegisterSchema(BaseModel):
    username: str
    password: str
    password_confirm: str

    @field_validator('username')
    @classmethod
    def username_valid(cls, v: str) -> str:
        return _validate_username(v)

    @model_validator(mode='after')
    def passwords_match(self) -> 'EinladungRegisterSchema':
        if self.password != self.password_confirm:
            raise ValueError('Passwords do not match')
        return self


class UserSchema(BaseModel):
    id: int
    username: str
    email: str
    is_staff: bool
    groups: list[str] = []
    permissions: list[str] = []
    mfa_method: str = 'email'

    model_config = {'from_attributes': True}


# ── MFA schemas ──────────────────────────────────────────────────────────────

class LoginSchema(BaseModel):
    username: str
    password: str


class MFAChallengeSchema(BaseModel):
    mfa_token: str
    method: str  # 'email' | 'totp'


class MFAVerifySchema(BaseModel):
    mfa_token: str
    pin: str


class MFAResendSchema(BaseModel):
    mfa_token: str = Field(max_length=64, pattern=r'^[\w-]+$')


class TokenPairSchema(BaseModel):
    access: str
    refresh: str


class TOTPSetupSchema(BaseModel):
    secret: str
    uri: str


class TOTPConfirmSchema(BaseModel):
    pin: str
