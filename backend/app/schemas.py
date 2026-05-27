from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.auth import validate_password_strength
from app.security import (
    validate_pass_number,
    validate_registration_code,
    validate_safe_text,
    validate_username,
)


class UserRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    registration_code: str = Field(min_length=4, max_length=32)

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        return validate_username(v)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        validate_password_strength(v)
        return v

    @field_validator("registration_code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return validate_registration_code(v)


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    new_password_confirm: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_change(self):
        if self.new_password != self.new_password_confirm:
            raise ValueError("Новый пароль и подтверждение не совпадают")
        if self.current_password == self.new_password:
            raise ValueError("Новый пароль должен отличаться от текущего")
        validate_password_strength(self.new_password)
        return self


class UserLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        return validate_username(v)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    role: str
    full_name: str = ""


class EmployeeInviteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=255)
    role: Literal["viewer", "operator"] = "viewer"

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, v: str) -> str:
        return validate_safe_text(v, field_name="ФИО", min_length=2, max_length=255)


class EmployeeInviteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    registration_code: str
    role: str
    is_used: bool
    user_id: int | None
    created_at: datetime


class RegisterPendingResponse(BaseModel):
    message: str
    email: str
    expires_in_minutes: int


class EmailVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class ResendVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class SecurityObjectBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    type: str = Field(min_length=1, max_length=128)
    location: str = Field(min_length=1, max_length=512)
    status: str = Field(default="активен")
    personnel_count: int = Field(ge=0, default=0)
    equipment: list[str] = Field(default_factory=list)
    description: str = ""

    @field_validator("name", "type", "location", "status")
    @classmethod
    def check_short_text(cls, v: str) -> str:
        return validate_safe_text(v, field_name="поле", min_length=1, max_length=512)

    @field_validator("description")
    @classmethod
    def check_description(cls, v: str) -> str:
        if not v:
            return ""
        return validate_safe_text(
            v, field_name="Описание", min_length=0, max_length=5000, allow_newlines=True
        )

    @field_validator("equipment")
    @classmethod
    def check_equipment(cls, v: list[str]) -> list[str]:
        return [
            validate_safe_text(item, field_name="Оборудование", max_length=128)
            for item in v
        ]


class SecurityObjectCreate(SecurityObjectBase):
    pass


class SecurityObjectUpdate(BaseModel):
    name: str | None = None
    type: str | None = None
    location: str | None = None
    status: str | None = None
    personnel_count: int | None = Field(default=None, ge=0)
    equipment: list[str] | None = None
    description: str | None = None

    @field_validator("name", "type", "location", "status")
    @classmethod
    def check_short_text_optional(cls, v: str | None) -> str | None:
        if v is None:
            return v
        return validate_safe_text(v, field_name="поле", min_length=1, max_length=512)

    @field_validator("description")
    @classmethod
    def check_description_optional(cls, v: str | None) -> str | None:
        if v is None or not v:
            return v if v is None else ""
        return validate_safe_text(
            v, field_name="Описание", min_length=0, max_length=5000, allow_newlines=True
        )


class SecurityObjectOut(SecurityObjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class PaginatedSecurityObjects(BaseModel):
    items: list[SecurityObjectOut]
    total: int
    page: int
    limit: int
    pages: int


class StatsOut(BaseModel):
    total: int
    active: int
    maintenance: int
    inactive: int
    by_type: dict[str, int]


class IncidentBase(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    incident_type: str = Field(min_length=1, max_length=128)
    level: int = Field(ge=1, le=5, default=3)
    status: str = Field(default="Открыт")
    description: str = ""
    security_object_id: int
    detected_at: datetime | None = None

    @field_validator("title", "incident_type", "status")
    @classmethod
    def check_incident_text(cls, v: str) -> str:
        return validate_safe_text(v, field_name="поле", min_length=1, max_length=255)

    @field_validator("description")
    @classmethod
    def check_incident_description(cls, v: str) -> str:
        if not v:
            return ""
        return validate_safe_text(
            v, field_name="Описание", min_length=0, max_length=5000, allow_newlines=True
        )


class IncidentCreate(IncidentBase):
    pass


class IncidentUpdate(BaseModel):
    title: str | None = None
    incident_type: str | None = None
    level: int | None = Field(default=None, ge=1, le=5)
    status: str | None = None
    description: str | None = None
    security_object_id: int | None = None
    detected_at: datetime | None = None
    closed_at: datetime | None = None

    @field_validator("title", "incident_type", "status")
    @classmethod
    def check_incident_text_optional(cls, v: str | None) -> str | None:
        if v is None:
            return v
        return validate_safe_text(v, field_name="поле", min_length=1, max_length=255)

    @field_validator("description")
    @classmethod
    def check_incident_description_optional(cls, v: str | None) -> str | None:
        if v is None or not v:
            return v if v is None else ""
        return validate_safe_text(
            v, field_name="Описание", min_length=0, max_length=5000, allow_newlines=True
        )


class IncidentOut(IncidentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    detected_at: datetime
    closed_at: datetime | None
    reporter_id: int | None
    security_object_name: str | None = None


class PaginatedIncidents(BaseModel):
    items: list[IncidentOut]
    total: int
    page: int
    limit: int
    pages: int


class PassNumberSuggestions(BaseModel):
    suggestions: list[str]
    default: str | None = None


class PassCreate(BaseModel):
    pass_number: str = Field(min_length=3, max_length=32)
    holder_name: str = Field(min_length=1, max_length=255)
    holder_type: str = Field(default="сотрудник")
    pass_type: str = Field(default="постоянный")
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    checkpoint_ids: list[int] = Field(min_length=1)

    @field_validator("pass_number")
    @classmethod
    def check_pass_number(cls, v: str) -> str:
        return validate_pass_number(v)

    @field_validator("holder_name", "holder_type")
    @classmethod
    def check_holder(cls, v: str) -> str:
        return validate_safe_text(v, field_name="поле", min_length=1, max_length=255)

    @field_validator("pass_type")
    @classmethod
    def validate_pass_type(cls, v: str) -> str:
        allowed = {"постоянный", "временный"}
        if v not in allowed:
            raise ValueError("pass_type должен быть 'постоянный' или 'временный'")
        return v

    @field_validator("checkpoint_ids")
    @classmethod
    def validate_checkpoint_ids(cls, v: list[int]) -> list[int]:
        if len(v) != len(set(v)):
            raise ValueError("КПП не должны повторяться")
        if any(i <= 0 for i in v):
            raise ValueError("Некорректный идентификатор КПП")
        return v


class PassUpdate(BaseModel):
    holder_name: str | None = None
    holder_type: str | None = None
    pass_type: str | None = None
    valid_until: datetime | None = None
    checkpoint_ids: list[int] | None = Field(default=None, min_length=1)
    status: str | None = None
    block_reason: str | None = None

    @field_validator("holder_name", "holder_type", "block_reason")
    @classmethod
    def check_holder_optional(cls, v: str | None) -> str | None:
        if v is None:
            return v
        return validate_safe_text(v, field_name="поле", min_length=1, max_length=500)

    @field_validator("checkpoint_ids")
    @classmethod
    def validate_checkpoint_ids(cls, v: list[int] | None) -> list[int] | None:
        if v is None:
            return v
        if len(v) != len(set(v)):
            raise ValueError("КПП не должны повторяться")
        if any(i <= 0 for i in v):
            raise ValueError("Некорректный идентификатор КПП")
        return v


class PassBlockRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
    admin_password: str = Field(min_length=1, max_length=128)

    @field_validator("reason")
    @classmethod
    def check_reason(cls, v: str) -> str:
        return validate_safe_text(v, field_name="Причина", min_length=3, max_length=500)


class PassUnblockRequest(BaseModel):
    admin_password: str = Field(min_length=1, max_length=128)


class PassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pass_number: str
    holder_name: str
    holder_type: str
    pass_type: str
    valid_from: datetime
    valid_until: datetime | None
    checkpoint_id: int
    checkpoint_ids: list[int] = Field(default_factory=list)
    status: str
    block_reason: str
    issued_by_id: int | None
    created_at: datetime
    checkpoint_name: str | None = None
    checkpoint_names: list[str] = Field(default_factory=list)


class PaginatedPasses(BaseModel):
    items: list[PassOut]
    total: int
    page: int
    limit: int
    pages: int


class AccessEventRegister(BaseModel):
    pass_number: str = Field(min_length=3, max_length=32)
    checkpoint_id: int
    direction: str

    @field_validator("pass_number")
    @classmethod
    def check_pass_number(cls, v: str) -> str:
        return validate_pass_number(v)

    @field_validator("direction")
    @classmethod
    def direction_in_out(cls, v: str) -> str:
        if v not in ("вход", "выход"):
            raise ValueError("direction должен быть 'вход' или 'выход'")
        return v


class AccessEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pass_id: int | None
    pass_number_scanned: str
    checkpoint_id: int
    direction: str
    event_time: datetime
    allowed: bool
    denial_reason: str
    incident_id: int | None
    checkpoint_name: str | None = None
    holder_name: str | None = None
    guard_notified: bool = False


class PaginatedAccessEvents(BaseModel):
    items: list[AccessEventOut]
    total: int
    page: int
    limit: int
    pages: int


class AccessEventDeleteRequest(BaseModel):
    admin_password: str = Field(min_length=1, max_length=128)


class AdminDeleteRequest(BaseModel):
    """Подтверждение удаления паролем администратора."""
    admin_password: str = Field(min_length=1, max_length=128)


class CheckpointOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    location: str
    type: str


class ErrorDetail(BaseModel):
    detail: str
    errors: list[dict[str, Any]] | None = None
