from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RecommendationItem(BaseModel):
    title: str = Field(max_length=180)
    message: str
    category: Literal["transportation", "food", "energy", "general"]
    recommendation_type: Literal["habit_change", "substitution", "efficiency", "planning", "goal_support"]
    priority: Literal["high", "medium", "low"]
    estimated_monthly_saving_kg: Decimal | None = None
    action_steps: list[str] = Field(default_factory=list, max_length=5)


class AICoachOutput(BaseModel):
    recommendations: list[RecommendationItem] = Field(min_length=1, max_length=5)


class WeeklyReportOutput(BaseModel):
    summary: str
    wins: list[str] = Field(default_factory=list, max_length=5)
    concerns: list[str] = Field(default_factory=list, max_length=5)
    next_week_focus: list[str] = Field(default_factory=list, max_length=5)


class AIRecommendationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    message: str
    category: str
    recommendation_type: str
    priority: str
    estimated_monthly_saving_kg: Decimal | None
    action_steps: list[str] | None
    model_used: str | None
    prompt_version: str
    accepted: bool
    dismissed: bool
    created_at: datetime


class GenerateRecommendationsRequest(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    max_recommendations: int = Field(default=5, ge=1, le=5)


class WeeklyReportRequest(BaseModel):
    week_start_date: date


class WeeklyReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    week_start_date: date
    week_end_date: date
    summary: str
    wins: list[str]
    concerns: list[str]
    next_week_focus: list[str]
    total_co2e_kg: Decimal
    model_used: str | None
    prompt_version: str
    created_at: datetime
