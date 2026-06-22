from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

GoalType = Literal["monthly_reduction", "weekly_reduction", "category_reduction"]
GoalStatus = Literal["active", "completed", "paused", "cancelled"]
GoalCategory = Literal["transportation", "food", "energy"]


class GoalBase(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    goal_type: GoalType
    category: GoalCategory | None = None
    baseline_start_date: date
    baseline_end_date: date
    target_start_date: date
    target_end_date: date
    target_reduction_kg: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    target_reduction_percent: Decimal | None = Field(default=None, gt=0, le=100, max_digits=5, decimal_places=2)
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_goal(self) -> "GoalBase":
        if self.baseline_start_date > self.baseline_end_date:
            raise ValueError("baseline_start_date must be before or equal to baseline_end_date")
        if self.target_start_date > self.target_end_date:
            raise ValueError("target_start_date must be before or equal to target_end_date")
        if self.goal_type == "category_reduction" and self.category is None:
            raise ValueError("category is required for category_reduction goals")
        if self.goal_type != "category_reduction" and self.category is not None:
            raise ValueError("category is only allowed for category_reduction goals")
        if self.target_reduction_kg is None and self.target_reduction_percent is None:
            raise ValueError("target_reduction_kg or target_reduction_percent is required")
        return self


class GoalCreate(GoalBase):
    pass


class GoalUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    category: GoalCategory | None = None
    baseline_start_date: date | None = None
    baseline_end_date: date | None = None
    target_start_date: date | None = None
    target_end_date: date | None = None
    target_reduction_kg: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    target_reduction_percent: Decimal | None = Field(default=None, gt=0, le=100, max_digits=5, decimal_places=2)
    notes: str | None = Field(default=None, max_length=1000)
    status: GoalStatus | None = None


class GoalRead(GoalBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime


class GoalProgressRead(BaseModel):
    goal: GoalRead
    baseline_co2e_kg: Decimal
    current_co2e_kg: Decimal
    reduction_kg: Decimal
    reduction_percent: Decimal
    target_reduction_kg: Decimal | None
    target_reduction_percent: Decimal | None
    completion_percent: Decimal
    status: str


def percent(value: Decimal, total: Decimal) -> Decimal:
    if total <= 0:
        return Decimal("0.00")
    return ((value / total) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
