from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.activity import ActivityType, DailyActivity
from app.models.ai import AIRecommendation, WeeklySustainabilityReport
from app.models.goal import Goal
from app.models.user import User


class AICoachRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_recent_activities(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
        limit: int,
    ) -> list[DailyActivity]:
        statement = (
            select(DailyActivity)
            .options(
                joinedload(DailyActivity.activity_type).joinedload(ActivityType.category),
                joinedload(DailyActivity.emission_record),
            )
            .where(
                DailyActivity.user_id == user.id,
                DailyActivity.activity_date >= start_date,
                DailyActivity.activity_date <= end_date,
            )
            .order_by(DailyActivity.activity_date.desc(), DailyActivity.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def list_active_goals(self, user: User) -> list[Goal]:
        statement = select(Goal).where(Goal.user_id == user.id, Goal.status == "active").order_by(Goal.created_at.desc())
        return list(self.db.scalars(statement).all())

    def create_recommendations(self, values: list[dict]) -> list[AIRecommendation]:
        recommendations = [AIRecommendation(**value) for value in values]
        self.db.add_all(recommendations)
        self.db.commit()
        for recommendation in recommendations:
            self.db.refresh(recommendation)
        return recommendations

    def list_recommendations(self, user: User, include_dismissed: bool = False) -> list[AIRecommendation]:
        filters = [AIRecommendation.user_id == user.id]
        if not include_dismissed:
            filters.append(AIRecommendation.dismissed.is_(False))
        statement = select(AIRecommendation).where(*filters).order_by(AIRecommendation.created_at.desc())
        return list(self.db.scalars(statement).all())

    def get_recommendation(self, user: User, recommendation_id: UUID) -> AIRecommendation | None:
        statement = select(AIRecommendation).where(
            AIRecommendation.id == recommendation_id,
            AIRecommendation.user_id == user.id,
        )
        return self.db.scalar(statement)

    def update_recommendation(self, recommendation: AIRecommendation, values: dict) -> AIRecommendation:
        for key, value in values.items():
            setattr(recommendation, key, value)
        self.db.add(recommendation)
        self.db.commit()
        self.db.refresh(recommendation)
        return recommendation

    def create_weekly_report(self, values: dict) -> WeeklySustainabilityReport:
        report = WeeklySustainabilityReport(**values)
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report

    def list_weekly_reports(self, user: User) -> list[WeeklySustainabilityReport]:
        statement = (
            select(WeeklySustainabilityReport)
            .where(WeeklySustainabilityReport.user_id == user.id)
            .order_by(WeeklySustainabilityReport.week_start_date.desc())
        )
        return list(self.db.scalars(statement).all())

    def default_window(self) -> tuple[date, date]:
        end_date = date.today()
        return end_date - timedelta(days=30), end_date
