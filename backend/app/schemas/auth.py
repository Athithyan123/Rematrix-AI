from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.user import (
    UserRead,
    UserRole,
    validate_mobile_digits,
    validate_password_strength,
)


class CustomerRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    mobile_number: str = Field(min_length=8, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str | None = Field(default=None, min_length=8, max_length=128)
    role: Literal["customer"] = "customer"

    @field_validator("mobile_number")
    @classmethod
    def check_mobile(cls, value: str) -> str:
        return validate_mobile_digits(value)

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "CustomerRegisterRequest":
        if self.confirm_password is not None and self.password != self.confirm_password:
            raise ValueError("Password and confirm password do not match.")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    expected_role: UserRole | None = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=12)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirmation do not match.")
        return self


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirmation do not match.")
        return self


class VerifyAccountRequest(BaseModel):
    token: str = Field(min_length=12)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    mobile_number: str | None = Field(default=None, min_length=8, max_length=30)
    address: str | None = Field(default=None, min_length=5, max_length=400)
    service_area: str | None = Field(default=None, min_length=2, max_length=160)
    organization_name: str | None = Field(default=None, min_length=2, max_length=180)
    contact_person: str | None = Field(default=None, min_length=2, max_length=120)
    service_location: str | None = Field(default=None, min_length=2, max_length=200)
    accepted_categories: list[str] | None = None
    accepted_component_categories: list[str] | None = None
    recycling_services: list[str] | None = None

    @field_validator("mobile_number")
    @classmethod
    def check_mobile(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_mobile_digits(value)


class AdminVerificationDecisionRequest(BaseModel):
    status: Literal["VERIFIED", "REJECTED"]
    notes: str | None = Field(default=None, max_length=500)
