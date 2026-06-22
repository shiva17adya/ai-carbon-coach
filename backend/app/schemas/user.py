from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=120)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str | None
    is_active: bool
    created_at: datetime


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=120)

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        return normalized or None


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserProfileBase(BaseModel):
    country: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=100)
    age: int | None = Field(default=None, ge=13, le=120)
    household_size: int | None = Field(default=None, ge=1, le=30)
    diet_type: Literal["vegetarian", "non_vegetarian", "vegan", "mixed", "other"] | None = None
    primary_transport: Literal["car", "bike", "bus", "metro", "walk", "cycle", "mixed", "other"] | None = None
    preferred_units: Literal["metric", "imperial"] = "metric"
    monthly_electricity_baseline: Decimal | None = Field(default=None, ge=0, le=100000)
    sustainability_goal: str | None = Field(default=None, max_length=1000)

    @field_validator("country", "city", "sustainability_goal")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        return normalized or None


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(BaseModel):
    country: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=100)
    age: int | None = Field(default=None, ge=13, le=120)
    household_size: int | None = Field(default=None, ge=1, le=30)
    diet_type: Literal["vegetarian", "non_vegetarian", "vegan", "mixed", "other"] | None = None
    primary_transport: Literal["car", "bike", "bus", "metro", "walk", "cycle", "mixed", "other"] | None = None
    preferred_units: Literal["metric", "imperial"] | None = None
    monthly_electricity_baseline: Decimal | None = Field(default=None, ge=0, le=100000)
    sustainability_goal: str | None = Field(default=None, max_length=1000)

    @field_validator("country", "city", "sustainability_goal")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        return normalized or None


class UserProfileRead(UserProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime


class UserWithProfileRead(UserRead):
    profile: UserProfileRead | None = None
