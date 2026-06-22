from datetime import date

from pydantic import BaseModel, Field


class RuleRecommendationRequest(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    store: bool = True
    max_recommendations: int = Field(default=5, ge=1, le=5)
