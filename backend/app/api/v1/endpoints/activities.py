from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.activity_repository import ActivityRepository
from app.schemas.activity import (
    ActivityCategoryCode,
    ActivityCreate,
    ActivityListResponse,
    ActivityRead,
    ActivitySummaryRead,
    ActivityTypeCode,
    ActivityTypeRead,
    ActivityUpdate,
)
from app.services.carbon_tracking_service import CarbonTrackingService

router = APIRouter()


def get_carbon_tracking_service(db: Session = Depends(get_db)) -> CarbonTrackingService:
    return CarbonTrackingService(ActivityRepository(db))


@router.get("/types", response_model=list[ActivityTypeRead])
def list_activity_types(
    service: CarbonTrackingService = Depends(get_carbon_tracking_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_activity_types()


@router.post("", response_model=ActivityRead, status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    service: CarbonTrackingService = Depends(get_carbon_tracking_service),
    current_user: User = Depends(get_current_user),
):
    return service.create_activity(current_user, payload)


@router.get("", response_model=ActivityListResponse)
def list_activities(
    category: ActivityCategoryCode | None = None,
    activity_type: ActivityTypeCode | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: CarbonTrackingService = Depends(get_carbon_tracking_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_activities(
        user=current_user,
        category=category,
        activity_type=activity_type,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset,
    )


@router.get("/summary", response_model=ActivitySummaryRead)
def get_activity_summary(
    start_date: date | None = None,
    end_date: date | None = None,
    service: CarbonTrackingService = Depends(get_carbon_tracking_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_summary(user=current_user, start_date=start_date, end_date=end_date)


@router.get("/{activity_id}", response_model=ActivityRead)
def get_activity(
    activity_id: UUID,
    service: CarbonTrackingService = Depends(get_carbon_tracking_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_activity(current_user, activity_id)


@router.patch("/{activity_id}", response_model=ActivityRead)
def update_activity(
    activity_id: UUID,
    payload: ActivityUpdate,
    service: CarbonTrackingService = Depends(get_carbon_tracking_service),
    current_user: User = Depends(get_current_user),
):
    return service.update_activity(current_user, activity_id, payload)


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_activity(
    activity_id: UUID,
    service: CarbonTrackingService = Depends(get_carbon_tracking_service),
    current_user: User = Depends(get_current_user),
):
    service.delete_activity(current_user, activity_id)
    return None
