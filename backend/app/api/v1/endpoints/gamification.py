from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    BadgeRead,
    GamificationEvaluationRead,
    GamificationSummaryRead,
    GreenPointTransactionRead,
    UserAchievementRead,
    UserBadgeRead,
    UserStreakRead,
)
from app.services.gamification_service import GamificationService

router = APIRouter()


def get_gamification_service(db: Session = Depends(get_db)) -> GamificationService:
    return GamificationService(GamificationRepository(db))


@router.get("/summary", response_model=GamificationSummaryRead)
def get_gamification_summary(
    service: GamificationService = Depends(get_gamification_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_summary(current_user)


@router.post("/evaluate", response_model=GamificationEvaluationRead)
def evaluate_gamification(
    service: GamificationService = Depends(get_gamification_service),
    current_user: User = Depends(get_current_user),
):
    return service.evaluate(current_user)


@router.get("/points", response_model=list[GreenPointTransactionRead])
def list_green_points(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GamificationService = Depends(get_gamification_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_points(current_user, limit, offset)


@router.get("/badges/catalog", response_model=list[BadgeRead])
def list_badge_catalog(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return GamificationRepository(db).list_badges()


@router.get("/badges", response_model=list[UserBadgeRead])
def list_user_badges(
    service: GamificationService = Depends(get_gamification_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_summary(current_user).badges


@router.get("/achievements", response_model=list[UserAchievementRead])
def list_user_achievements(
    service: GamificationService = Depends(get_gamification_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_summary(current_user).achievements


@router.get("/streaks", response_model=list[UserStreakRead])
def list_user_streaks(
    service: GamificationService = Depends(get_gamification_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_summary(current_user).streaks
