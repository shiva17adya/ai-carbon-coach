from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.emission_repository import EmissionRepository
from app.schemas.activity import ActivityCategoryCode, ActivityTypeCode
from app.schemas.emission import (
    EmissionFactorCreate,
    EmissionFactorRead,
    EmissionFactorUpdate,
    EmissionSeriesResponse,
    PeriodEmissionRead,
)
from app.services.carbon_calculation_service import CarbonCalculationService

router = APIRouter()


def get_calculation_service(db: Session = Depends(get_db)) -> CarbonCalculationService:
    return CarbonCalculationService(EmissionRepository(db))


@router.get("/factors", response_model=list[EmissionFactorRead])
def list_emission_factors(
    activity_type: ActivityTypeCode | None = None,
    category: ActivityCategoryCode | None = None,
    active_only: bool = True,
    service: CarbonCalculationService = Depends(get_calculation_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_emission_factors(
        activity_type=activity_type,
        category=category,
        active_only=active_only,
    )


@router.post("/factors", response_model=EmissionFactorRead)
def create_emission_factor(
    payload: EmissionFactorCreate,
    service: CarbonCalculationService = Depends(get_calculation_service),
    current_user: User = Depends(get_current_user),
):
    return service.create_emission_factor(payload)


@router.patch("/factors/{factor_id}", response_model=EmissionFactorRead)
def update_emission_factor(
    factor_id: UUID,
    payload: EmissionFactorUpdate,
    service: CarbonCalculationService = Depends(get_calculation_service),
    current_user: User = Depends(get_current_user),
):
    return service.update_emission_factor(factor_id, payload)


@router.get("/daily", response_model=PeriodEmissionRead)
def get_daily_emissions(
    target_date: date = Query(..., description="Date to summarize, in YYYY-MM-DD format"),
    service: CarbonCalculationService = Depends(get_calculation_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_daily_emissions(user=current_user, target_date=target_date)


@router.get("/weekly", response_model=PeriodEmissionRead)
def get_weekly_emissions(
    week_start: date = Query(..., description="Any date in the week to summarize"),
    service: CarbonCalculationService = Depends(get_calculation_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_weekly_emissions(user=current_user, week_start=week_start)


@router.get("/monthly", response_model=PeriodEmissionRead)
def get_monthly_emissions(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    service: CarbonCalculationService = Depends(get_calculation_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_monthly_emissions(user=current_user, year=year, month=month)


@router.get("/series", response_model=EmissionSeriesResponse)
def get_emission_series(
    granularity: str = Query(..., pattern="^(daily|weekly|monthly)$"),
    start_date: date = Query(...),
    end_date: date = Query(...),
    service: CarbonCalculationService = Depends(get_calculation_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_emission_series(
        user=current_user,
        granularity=granularity,
        start_date=start_date,
        end_date=end_date,
    )
