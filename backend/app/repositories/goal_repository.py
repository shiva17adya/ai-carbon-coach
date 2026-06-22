from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.activity import ActivityCategory, ActivityType, CarbonEmissionRecord, DailyActivity
from app.models.goal import Goal
from app.models.user import User


class GoalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user: User, values: dict) -> Goal:
        goal = Goal(user_id=user.id, **values)
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def list_for_user(self, user: User, status: str | None = None) -> list[Goal]:
        filters = [Goal.user_id == user.id]
        if status is not None:
            filters.append(Goal.status == status)
        statement = select(Goal).where(*filters).order_by(Goal.created_at.desc())
        return list(self.db.scalars(statement).all())

    def get_for_user(self, user: User, goal_id: UUID) -> Goal | None:
        statement = select(Goal).where(Goal.id == goal_id, Goal.user_id == user.id)
        return self.db.scalar(statement)

    def update(self, goal: Goal, values: dict) -> Goal:
        for key, value in values.items():
            setattr(goal, key, value)
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def delete(self, goal: Goal) -> None:
        self.db.delete(goal)
        self.db.commit()

    def total_emissions(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
        category: str | None = None,
    ) -> Decimal:
        statement = select(func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0)).select_from(
            CarbonEmissionRecord
        )
        if category is not None:
            statement = (
                statement.join(DailyActivity, CarbonEmissionRecord.daily_activity_id == DailyActivity.id)
                .join(ActivityType, DailyActivity.activity_type_id == ActivityType.id)
                .join(ActivityCategory, ActivityType.category_id == ActivityCategory.id)
                .where(ActivityCategory.code == category)
            )
        statement = statement.where(
            CarbonEmissionRecord.user_id == user.id,
            CarbonEmissionRecord.activity_date >= start_date,
            CarbonEmissionRecord.activity_date <= end_date,
        )
        return Decimal(self.db.scalar(statement) or 0)
