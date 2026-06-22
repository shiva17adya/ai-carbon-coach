from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.activity import (
    ActivityCategory,
    ActivityType,
    CarbonEmissionRecord,
    DailyActivity,
    EmissionFactor,
)
from app.models.user import User


class ActivityRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_activity_types(self) -> list[ActivityType]:
        statement = (
            select(ActivityType)
            .options(joinedload(ActivityType.category))
            .where(ActivityType.is_active.is_(True))
            .order_by(ActivityCategory.code, ActivityType.name)
            .join(ActivityType.category)
        )
        return list(self.db.scalars(statement).all())

    def get_activity_type_by_code(self, code: str) -> ActivityType | None:
        statement = (
            select(ActivityType)
            .options(joinedload(ActivityType.category))
            .where(ActivityType.code == code, ActivityType.is_active.is_(True))
        )
        return self.db.scalar(statement)

    def get_emission_factor(
        self,
        *,
        activity_type_id: UUID,
        unit: str,
        activity_date: date,
        region: str = "global",
    ) -> EmissionFactor | None:
        statement = (
            select(EmissionFactor)
            .where(
                EmissionFactor.activity_type_id == activity_type_id,
                EmissionFactor.unit == unit,
                EmissionFactor.is_active.is_(True),
                EmissionFactor.valid_from <= activity_date,
                (EmissionFactor.valid_to.is_(None)) | (EmissionFactor.valid_to >= activity_date),
                (EmissionFactor.region == region) | (EmissionFactor.region.is_(None)),
            )
            .order_by(EmissionFactor.region.desc(), EmissionFactor.valid_from.desc())
            .limit(1)
        )
        return self.db.scalar(statement)

    def create_activity(self, user: User, values: dict) -> DailyActivity:
        activity = DailyActivity(user_id=user.id, **values)
        self.db.add(activity)
        self.db.flush()
        return activity

    def get_activity_for_user(self, user: User, activity_id: UUID) -> DailyActivity | None:
        statement = (
            select(DailyActivity)
            .options(
                joinedload(DailyActivity.activity_type).joinedload(ActivityType.category),
                joinedload(DailyActivity.emission_record),
            )
            .where(DailyActivity.id == activity_id, DailyActivity.user_id == user.id)
        )
        return self.db.scalar(statement)

    def list_activities(
        self,
        *,
        user: User,
        category: str | None = None,
        activity_type: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[DailyActivity], int]:
        filters = [DailyActivity.user_id == user.id]
        if category is not None:
            filters.append(ActivityCategory.code == category)
        if activity_type is not None:
            filters.append(ActivityType.code == activity_type)
        if start_date is not None:
            filters.append(DailyActivity.activity_date >= start_date)
        if end_date is not None:
            filters.append(DailyActivity.activity_date <= end_date)

        base = (
            select(DailyActivity)
            .join(DailyActivity.activity_type)
            .join(ActivityType.category)
            .where(*filters)
        )
        count_statement = select(func.count()).select_from(base.subquery())
        total = self.db.scalar(count_statement) or 0

        statement = (
            base.options(
                joinedload(DailyActivity.activity_type).joinedload(ActivityType.category),
                joinedload(DailyActivity.emission_record),
            )
            .order_by(DailyActivity.activity_date.desc(), DailyActivity.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(statement).all()), total

    def update_activity(self, activity: DailyActivity, values: dict) -> DailyActivity:
        for key, value in values.items():
            setattr(activity, key, value)
        self.db.add(activity)
        self.db.flush()
        return activity

    def upsert_emission_record(
        self,
        *,
        activity: DailyActivity,
        emission_factor: EmissionFactor,
        co2e_kg: Decimal,
        calculation_version: str = "v1",
    ) -> CarbonEmissionRecord:
        record = activity.emission_record
        values = {
            "user_id": activity.user_id,
            "daily_activity_id": activity.id,
            "emission_factor_id": emission_factor.id,
            "activity_date": activity.activity_date,
            "quantity": activity.quantity,
            "unit": activity.unit,
            "factor_kg_co2e": emission_factor.factor_kg_co2e,
            "co2e_kg": co2e_kg,
            "calculation_version": calculation_version,
        }
        if record is None:
            record = CarbonEmissionRecord(**values)
        else:
            for key, value in values.items():
                setattr(record, key, value)

        self.db.add(record)
        self.db.flush()
        return record

    def delete_activity(self, activity: DailyActivity) -> None:
        self.db.delete(activity)
        self.db.commit()

    def commit_and_refresh(self, activity: DailyActivity) -> DailyActivity:
        self.db.commit()
        self.db.refresh(activity)
        return activity

    def rollback(self) -> None:
        self.db.rollback()

    def get_summary(
        self,
        *,
        user: User,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Decimal | int]:
        filters = [CarbonEmissionRecord.user_id == user.id]
        if start_date is not None:
            filters.append(CarbonEmissionRecord.activity_date >= start_date)
        if end_date is not None:
            filters.append(CarbonEmissionRecord.activity_date <= end_date)

        statement = (
            select(
                ActivityCategory.code,
                func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0),
                func.count(CarbonEmissionRecord.id),
            )
            .join(DailyActivity, CarbonEmissionRecord.daily_activity_id == DailyActivity.id)
            .join(ActivityType, DailyActivity.activity_type_id == ActivityType.id)
            .join(ActivityCategory, ActivityType.category_id == ActivityCategory.id)
            .where(*filters)
            .group_by(ActivityCategory.code)
        )

        summary: dict[str, Decimal | int] = {
            "total_co2e_kg": Decimal("0"),
            "transportation_co2e_kg": Decimal("0"),
            "food_co2e_kg": Decimal("0"),
            "energy_co2e_kg": Decimal("0"),
            "activity_count": 0,
        }
        for category_code, co2e_kg, count in self.db.execute(statement).all():
            value = Decimal(co2e_kg)
            summary["total_co2e_kg"] = Decimal(summary["total_co2e_kg"]) + value
            summary[f"{category_code}_co2e_kg"] = value
            summary["activity_count"] = int(summary["activity_count"]) + int(count)
        return summary
