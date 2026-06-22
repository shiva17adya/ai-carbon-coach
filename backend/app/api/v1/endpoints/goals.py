from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.goal_repository import GoalRepository
from app.schemas.goal import GoalCreate, GoalProgressRead, GoalRead, GoalStatus, GoalUpdate
from app.services.goal_service import GoalService

router = APIRouter()


def get_goal_service(db: Session = Depends(get_db)) -> GoalService:
    return GoalService(GoalRepository(db))


@router.post("", response_model=GoalRead, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: GoalCreate,
    service: GoalService = Depends(get_goal_service),
    current_user: User = Depends(get_current_user),
):
    return service.create_goal(current_user, payload)


@router.get("", response_model=list[GoalRead])
def list_goals(
    status_filter: GoalStatus | None = None,
    service: GoalService = Depends(get_goal_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_goals(current_user, status_filter)


@router.get("/{goal_id}", response_model=GoalRead)
def get_goal(
    goal_id: UUID,
    service: GoalService = Depends(get_goal_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_goal(current_user, goal_id)


@router.patch("/{goal_id}", response_model=GoalRead)
def update_goal(
    goal_id: UUID,
    payload: GoalUpdate,
    service: GoalService = Depends(get_goal_service),
    current_user: User = Depends(get_current_user),
):
    return service.update_goal(current_user, goal_id, payload)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: UUID,
    service: GoalService = Depends(get_goal_service),
    current_user: User = Depends(get_current_user),
):
    service.delete_goal(current_user, goal_id)
    return None


@router.get("/{goal_id}/progress", response_model=GoalProgressRead)
def get_goal_progress(
    goal_id: UUID,
    service: GoalService = Depends(get_goal_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_progress(current_user, goal_id)
