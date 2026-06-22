from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PredictionRequest(BaseModel):
    horizon_days: int = Field(default=30, ge=1, le=90)
    training_days: int = Field(default=180, ge=14, le=730)
    prediction_start_date: date | None = None
    store: bool = True


class PredictionPointRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | None = None
    prediction_date: date
    predicted_total_co2e_kg: Decimal
    lower_bound_kg: Decimal
    upper_bound_kg: Decimal


class PredictionRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_name: str
    model_version: str
    training_start_date: date | None
    training_end_date: date | None
    prediction_start_date: date
    prediction_end_date: date
    horizon_days: int
    training_days: int
    mae_kg: Decimal | None
    metadata_: dict | None = None
    created_at: datetime
    predictions: list[PredictionPointRead] = []


class FeatureEngineeringRead(BaseModel):
    features: list[str]
    target: str
    description: str


class ModelSelectionRead(BaseModel):
    primary_model: str
    fallback_model: str
    minimum_training_days: int
    rationale: str
