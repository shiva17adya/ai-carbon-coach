from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.ai_repository import AICoachRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.ai import (
    AIRecommendationRead,
    GenerateRecommendationsRequest,
    WeeklyReportRead,
    WeeklyReportRequest,
)
from app.schemas.recommendation import RuleRecommendationRequest
from app.services.ai_coach_service import AICoachService
from app.services.recommendation_engine_service import RecommendationEngineService

router = APIRouter()


def get_ai_coach_service(db: Session = Depends(get_db)) -> AICoachService:
    return AICoachService(AICoachRepository(db), AnalyticsRepository(db))


def get_recommendation_engine_service(db: Session = Depends(get_db)) -> RecommendationEngineService:
    return RecommendationEngineService(AICoachRepository(db), AnalyticsRepository(db))


@router.post("/recommendations/generate", response_model=list[AIRecommendationRead])
def generate_recommendations(
    payload: GenerateRecommendationsRequest,
    service: AICoachService = Depends(get_ai_coach_service),
    current_user: User = Depends(get_current_user),
):
    return service.generate_recommendations(user=current_user, payload=payload)


@router.post("/recommendations/rules/generate", response_model=list[AIRecommendationRead])
def generate_rule_recommendations(
    payload: RuleRecommendationRequest,
    service: RecommendationEngineService = Depends(get_recommendation_engine_service),
    current_user: User = Depends(get_current_user),
):
    return service.generate_rule_recommendations(user=current_user, payload=payload)


@router.get("/recommendations", response_model=list[AIRecommendationRead])
def list_recommendations(
    include_dismissed: bool = False,
    service: AICoachService = Depends(get_ai_coach_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_recommendations(current_user, include_dismissed)


@router.post("/recommendations/{recommendation_id}/accept", response_model=AIRecommendationRead)
def accept_recommendation(
    recommendation_id: UUID,
    service: AICoachService = Depends(get_ai_coach_service),
    current_user: User = Depends(get_current_user),
):
    return service.accept_recommendation(current_user, recommendation_id)


@router.post("/recommendations/{recommendation_id}/dismiss", response_model=AIRecommendationRead)
def dismiss_recommendation(
    recommendation_id: UUID,
    service: AICoachService = Depends(get_ai_coach_service),
    current_user: User = Depends(get_current_user),
):
    return service.dismiss_recommendation(current_user, recommendation_id)


@router.post("/weekly-report/generate", response_model=WeeklyReportRead)
def generate_weekly_report(
    payload: WeeklyReportRequest,
    service: AICoachService = Depends(get_ai_coach_service),
    current_user: User = Depends(get_current_user),
):
    return service.generate_weekly_report(user=current_user, payload=payload)


@router.get("/weekly-reports", response_model=list[WeeklyReportRead])
def list_weekly_reports(
    service: AICoachService = Depends(get_ai_coach_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_weekly_reports(current_user)
