from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.activity import ActivityTypeCode, ActivityUnit


class EmissionFactorCreate(BaseModel):
    activity_type: ActivityTypeCode
    unit: ActivityUnit
    factor_kg_co2e: Decimal = Field(gt=0, max_digits=12, decimal_places=6)
    source: str | None = Field(default=None, max_length=255)
    region: str | None = Field(default="global", max_length=80)
    valid_from: date
    valid_to: date | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> "EmissionFactorCreate":
        if self.valid_to is not None and self.valid_to < self.valid_from:
            raise ValueError("valid_to must be after or equal to valid_from")
        return self


class EmissionFactorUpdate(BaseModel):
    factor_kg_co2e: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)
    source: str | None = Field(default=None, max_length=255)
    region: str | None = Field(default=None, max_length=80)
    valid_from: date | None = None
    valid_to: date | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "EmissionFactorUpdate":
        if self.valid_from is not None and self.valid_to is not None and self.valid_to < self.valid_from:
            raise ValueError("valid_to must be after or equal to valid_from")
        return self


class EmissionFactorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    activity_type: str
    category: str
    unit: str
    factor_kg_co2e: Decimal
    source: str | None
    region: str | None
    valid_from: date
    valid_to: date | None
    is_active: bool


class CategoryEmissionRead(BaseModel):
    category: str
    co2e_kg: Decimal
    percentage: Decimal


class PeriodEmissionRead(BaseModel):
    period_start: date
    period_end: date
    total_co2e_kg: Decimal
    transportation_co2e_kg: Decimal
    food_co2e_kg: Decimal
    energy_co2e_kg: Decimal
    activity_count: int
    categories: list[CategoryEmissionRead]


class EmissionSeriesResponse(BaseModel):
    granularity: str
    items: list[PeriodEmissionRead]
