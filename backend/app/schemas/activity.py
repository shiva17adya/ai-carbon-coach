from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ActivityCategoryCode = Literal["transportation", "food", "energy"]
ActivityTypeCode = Literal[
    "car",
    "bike",
    "bus",
    "metro",
    "flight",
    "vegetarian",
    "non_vegetarian",
    "dairy",
    "electricity",
    "ac_usage",
]
ActivityUnit = Literal["km", "meal", "serving", "kwh", "hour"]

ACTIVITY_TYPE_UNITS: dict[str, str] = {
    "car": "km",
    "bike": "km",
    "bus": "km",
    "metro": "km",
    "flight": "km",
    "vegetarian": "meal",
    "non_vegetarian": "meal",
    "dairy": "serving",
    "electricity": "kwh",
    "ac_usage": "hour",
}


class ActivityTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    default_unit: str
    category_code: str
    category_name: str


class EmissionRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    emission_factor_id: UUID
    factor_kg_co2e: Decimal
    co2e_kg: Decimal
    calculation_version: str
    calculated_at: datetime


class ActivityCreate(BaseModel):
    activity_type: ActivityTypeCode
    activity_date: date
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    unit: ActivityUnit | None = None
    notes: str | None = Field(default=None, max_length=1000)
    metadata: dict[str, Any] | None = None

    @field_validator("activity_date")
    @classmethod
    def date_cannot_be_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Activity date cannot be in the future")
        return value

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def validate_unit_matches_activity(self) -> "ActivityCreate":
        expected_unit = ACTIVITY_TYPE_UNITS[self.activity_type]
        if self.unit is None:
            self.unit = expected_unit
        elif self.unit != expected_unit:
            raise ValueError(f"{self.activity_type} must be logged in {expected_unit}")
        return self


class ActivityUpdate(BaseModel):
    activity_type: ActivityTypeCode | None = None
    activity_date: date | None = None
    quantity: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    unit: ActivityUnit | None = None
    notes: str | None = Field(default=None, max_length=1000)
    metadata: dict[str, Any] | None = None

    @field_validator("activity_date")
    @classmethod
    def date_cannot_be_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Activity date cannot be in the future")
        return value

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def validate_unit_when_activity_is_supplied(self) -> "ActivityUpdate":
        if self.activity_type is not None and self.unit is not None:
            expected_unit = ACTIVITY_TYPE_UNITS[self.activity_type]
            if self.unit != expected_unit:
                raise ValueError(f"{self.activity_type} must be logged in {expected_unit}")
        return self


class ActivityRead(BaseModel):
    id: UUID
    activity_type: str
    category: str
    activity_date: date
    quantity: Decimal
    unit: str
    notes: str | None
    metadata: dict[str, Any] | None
    co2e_kg: Decimal | None
    emission_factor: Decimal | None
    created_at: datetime
    updated_at: datetime


class ActivityListResponse(BaseModel):
    items: list[ActivityRead]
    total: int


class ActivitySummaryRead(BaseModel):
    total_co2e_kg: Decimal
    transportation_co2e_kg: Decimal
    food_co2e_kg: Decimal
    energy_co2e_kg: Decimal
    activity_count: int
