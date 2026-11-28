import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

_PHONE = re.compile(r"^\+?\d{10,15}$")


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(description="Digits with optional leading +, e.g. +923001234567 or 03001234567")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Name is too short")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        v = re.sub(r"[\s-]", "", v)
        if not _PHONE.match(v):
            raise ValueError("Phone must be 10 to 15 digits, optionally starting with +")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=200)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access token lifetime in seconds")


class UserOut(BaseModel):
    """The signed-in user's own account. Phone is included because it is their own."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    phone: str
    is_admin: bool


class AuthOut(BaseModel):
    user: UserOut
    tokens: TokenPair
