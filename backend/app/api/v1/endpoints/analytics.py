from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    CategoryBreakdownResponse,
    DashboardAnalyticsResponse,
    FootprintSeriesResponse,
    ReductionProgressResponse,
    TopEmissionSourcesResponse,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter()


def get_analytics_service(db: Session = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(AnalyticsRepository(db))


def default_start_date() -> date:
    return date.today() - timedelta(days=30)


@router.get("/footprint/daily", response_model=FootprintSeriesResponse)
def get_daily_carbon_footprint(
    start_date: date = Query(default_factory=default_start_date),
    end_date: date = Query(default_factory=date.today),
    service: AnalyticsService = Depends(get_analytics_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_daily_footprint(user=current_user, start_date=start_date, end_date=end_date)


@router.get("/footprint/weekly", response_model=FootprintSeriesResponse)
def get_weekly_carbon_footprint(
    start_date: date = Query(default_factory=default_start_date),
    end_date: date = Query(default_factory=date.today),
    service: AnalyticsService = Depends(get_analytics_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_weekly_footprint(user=current_user, start_date=start_date, end_date=end_date)


@router.get("/footprint/monthly", response_model=FootprintSeriesResponse)
def get_monthly_carbon_footprint(
    start_date: date = Query(default_factory=default_start_date),
    end_date: date = Query(default_factory=date.today),
    service: AnalyticsService = Depends(get_analytics_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_monthly_footprint(user=current_user, start_date=start_date, end_date=end_date)


@router.get("/categories", response_model=CategoryBreakdownResponse)
def get_category_wise_emissions(
    start_date: date = Query(default_factory=default_start_date),
    end_date: date = Query(default_factory=date.today),
    service: AnalyticsService = Depends(get_analytics_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_category_breakdown(user=current_user, start_date=start_date, end_date=end_date)


@router.get("/top-sources", response_model=TopEmissionSourcesResponse)
def get_top_emission_sources(
    start_date: date = Query(default_factory=default_start_date),
    end_date: date = Query(default_factory=date.today),
    limit: int = Query(default=5, ge=1, le=20),
    service: AnalyticsService = Depends(get_analytics_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_top_sources(user=current_user, start_date=start_date, end_date=end_date, limit=limit)


@router.get("/reduction-progress", response_model=ReductionProgressResponse)
def get_reduction_progress(
    baseline_start_date: date = Query(...),
    baseline_end_date: date = Query(...),
    current_start_date: date = Query(...),
    current_end_date: date = Query(...),
    target_reduction_percent: Decimal = Query(default=Decimal("10"), ge=0, le=100),
    service: AnalyticsService = Depends(get_analytics_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_reduction_progress(
        user=current_user,
        baseline_start_date=baseline_start_date,
        baseline_end_date=baseline_end_date,
        current_start_date=current_start_date,
        current_end_date=current_end_date,
        target_reduction_percent=target_reduction_percent,
    )


@router.get("/dashboard", response_model=DashboardAnalyticsResponse)
def get_dashboard_analytics(
    start_date: date = Query(default_factory=default_start_date),
    end_date: date = Query(default_factory=date.today),
    top_sources_limit: int = Query(default=5, ge=1, le=20),
    service: AnalyticsService = Depends(get_analytics_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_dashboard_overview(
        user=current_user,
        start_date=start_date,
        end_date=end_date,
        top_sources_limit=top_sources_limit,
    )
