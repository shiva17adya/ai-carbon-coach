from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class CategoryBreakdownItem(BaseModel):
    category: str
    co2e_kg: Decimal
    percentage: Decimal


class FootprintDataPoint(BaseModel):
    period_start: date
    period_end: date
    total_co2e_kg: Decimal
    transportation_co2e_kg: Decimal
    food_co2e_kg: Decimal
    energy_co2e_kg: Decimal
    activity_count: int


class FootprintSeriesResponse(BaseModel):
    granularity: str
    start_date: date
    end_date: date
    points: list[FootprintDataPoint]


class CategoryBreakdownResponse(BaseModel):
    start_date: date
    end_date: date
    total_co2e_kg: Decimal
    categories: list[CategoryBreakdownItem]


class TopEmissionSource(BaseModel):
    activity_type: str
    activity_name: str
    category: str
    total_co2e_kg: Decimal
    activity_count: int
    percentage: Decimal


class TopEmissionSourcesResponse(BaseModel):
    start_date: date
    end_date: date
    total_co2e_kg: Decimal
    sources: list[TopEmissionSource]


class ReductionProgressResponse(BaseModel):
    baseline_start_date: date
    baseline_end_date: date
    current_start_date: date
    current_end_date: date
    baseline_co2e_kg: Decimal
    current_co2e_kg: Decimal
    reduction_kg: Decimal
    reduction_percent: Decimal
    target_reduction_percent: Decimal = Field(ge=0, le=100)
    target_reduction_kg: Decimal
    completion_percent: Decimal
    status: str


class DashboardAnalyticsResponse(BaseModel):
    daily: FootprintSeriesResponse
    weekly: FootprintSeriesResponse
    monthly: FootprintSeriesResponse
    category_breakdown: CategoryBreakdownResponse
    top_sources: TopEmissionSourcesResponse
