from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.activity import ActivityCategory, ActivityType, CarbonEmissionRecord, DailyActivity
from app.models.ml import FootprintPrediction, FootprintPredictionRun
from app.models.user import User


class MLPredictionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def daily_feature_rows(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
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
        rows_by_date: dict[date, dict] = {}
        for activity_date, category, co2e_kg, count in self.db.execute(statement).all():
            row = rows_by_date.setdefault(
                activity_date,
                {
                    "date": activity_date,
                    "transportation_co2e_kg": Decimal("0"),
                    "food_co2e_kg": Decimal("0"),
                    "energy_co2e_kg": Decimal("0"),
                    "activity_count": 0,
                    "total_co2e_kg": Decimal("0"),
                },
            )
            value = Decimal(co2e_kg)
            row[f"{category}_co2e_kg"] = value
            row["activity_count"] += int(count)
            row["total_co2e_kg"] += value
        return [rows_by_date[key] for key in sorted(rows_by_date)]

    def create_prediction_run(self, values: dict, predictions: list[dict]) -> FootprintPredictionRun:
        run = FootprintPredictionRun(**values)
        self.db.add(run)
        self.db.flush()
        for prediction in predictions:
            self.db.add(FootprintPrediction(run_id=run.id, user_id=run.user_id, **prediction))
        self.db.commit()
        self.db.refresh(run)
        return run

    def list_runs(self, user: User, limit: int, offset: int) -> list[FootprintPredictionRun]:
        statement = (
            select(FootprintPredictionRun)
            .where(FootprintPredictionRun.user_id == user.id)
            .order_by(FootprintPredictionRun.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(statement).all())

    def get_run(self, user: User, run_id: UUID) -> FootprintPredictionRun | None:
        statement = select(FootprintPredictionRun).where(
            FootprintPredictionRun.id == run_id,
            FootprintPredictionRun.user_id == user.id,
        )
        return self.db.scalar(statement)

    def get_run_predictions(self, user: User, run_id: UUID) -> list[FootprintPrediction]:
        statement = (
            select(FootprintPrediction)
            .where(FootprintPrediction.run_id == run_id, FootprintPrediction.user_id == user.id)
            .order_by(FootprintPrediction.prediction_date)
        )
        return list(self.db.scalars(statement).all())
