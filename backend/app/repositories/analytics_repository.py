from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.activity import ActivityCategory, ActivityType, CarbonEmissionRecord, DailyActivity
from app.models.user import User


class AnalyticsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def aggregate_by_day_and_category(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
    ) -> list[tuple[date, str, Decimal, int]]:
        statement = (
            select(
                CarbonEmissionRecord.activity_date,
                ActivityCategory.code,
                func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0),
                func.count(CarbonEmissionRecord.id),
            )
            .join(DailyActivity, CarbonEmissionRecord.daily_activity_id == DailyActivity.id)
            .join(ActivityType, DailyActivity.activity_type_id == ActivityType.id)
            .join(ActivityCategory, ActivityType.category_id == ActivityCategory.id)
            .where(
                CarbonEmissionRecord.user_id == user.id,
                CarbonEmissionRecord.activity_date >= start_date,
                CarbonEmissionRecord.activity_date <= end_date,
            )
            .group_by(CarbonEmissionRecord.activity_date, ActivityCategory.code)
            .order_by(CarbonEmissionRecord.activity_date)
        )
        return [(row[0], row[1], Decimal(row[2]), int(row[3])) for row in self.db.execute(statement).all()]

    def aggregate_by_category(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
    ) -> list[tuple[str, Decimal, int]]:
        statement = (
            select(
                ActivityCategory.code,
                func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0),
                func.count(CarbonEmissionRecord.id),
            )
            .join(DailyActivity, CarbonEmissionRecord.daily_activity_id == DailyActivity.id)
            .join(ActivityType, DailyActivity.activity_type_id == ActivityType.id)
            .join(ActivityCategory, ActivityType.category_id == ActivityCategory.id)
            .where(
                CarbonEmissionRecord.user_id == user.id,
                CarbonEmissionRecord.activity_date >= start_date,
                CarbonEmissionRecord.activity_date <= end_date,
            )
            .group_by(ActivityCategory.code)
            .order_by(ActivityCategory.code)
        )
        return [(row[0], Decimal(row[1]), int(row[2])) for row in self.db.execute(statement).all()]

    def aggregate_top_sources(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
        limit: int,
    ) -> list[tuple[str, str, str, Decimal, int]]:
        statement = (
            select(
                ActivityType.code,
                ActivityType.name,
                ActivityCategory.code,
                func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0).label("total_co2e_kg"),
                func.count(CarbonEmissionRecord.id),
            )
            .join(DailyActivity, CarbonEmissionRecord.daily_activity_id == DailyActivity.id)
            .join(ActivityType, DailyActivity.activity_type_id == ActivityType.id)
            .join(ActivityCategory, ActivityType.category_id == ActivityCategory.id)
            .where(
                CarbonEmissionRecord.user_id == user.id,
                CarbonEmissionRecord.activity_date >= start_date,
                CarbonEmissionRecord.activity_date <= end_date,
            )
            .group_by(ActivityType.code, ActivityType.name, ActivityCategory.code)
            .order_by(func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0).desc())
            .limit(limit)
        )
        return [(row[0], row[1], row[2], Decimal(row[3]), int(row[4])) for row in self.db.execute(statement).all()]

    def total_emissions(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
    ) -> Decimal:
        statement = select(func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0)).where(
            CarbonEmissionRecord.user_id == user.id,
            CarbonEmissionRecord.activity_date >= start_date,
            CarbonEmissionRecord.activity_date <= end_date,
        )
        return Decimal(self.db.scalar(statement) or 0)
