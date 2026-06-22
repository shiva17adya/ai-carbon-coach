from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.activity import ActivityCategory, ActivityType, CarbonEmissionRecord, DailyActivity, EmissionFactor
from app.models.user import User


class EmissionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_activity_type_by_code(self, code: str) -> ActivityType | None:
        statement = (
            select(ActivityType)
            .options(joinedload(ActivityType.category))
            .where(ActivityType.code == code, ActivityType.is_active.is_(True))
        )
        return self.db.scalar(statement)

    def list_factors(
        self,
        *,
        activity_type: str | None = None,
        category: str | None = None,
        active_only: bool = True,
    ) -> list[EmissionFactor]:
        filters = []
        if active_only:
            filters.append(EmissionFactor.is_active.is_(True))
        if activity_type is not None:
            filters.append(ActivityType.code == activity_type)
        if category is not None:
            filters.append(ActivityCategory.code == category)

        statement = (
            select(EmissionFactor)
            .join(EmissionFactor.activity_type)
            .join(ActivityType.category)
            .options(joinedload(EmissionFactor.activity_type).joinedload(ActivityType.category))
            .where(*filters)
            .order_by(ActivityCategory.code, ActivityType.code, EmissionFactor.valid_from.desc())
        )
        return list(self.db.scalars(statement).all())

    def get_factor(self, factor_id: UUID) -> EmissionFactor | None:
        statement = (
            select(EmissionFactor)
            .options(joinedload(EmissionFactor.activity_type).joinedload(ActivityType.category))
            .where(EmissionFactor.id == factor_id)
        )
        return self.db.scalar(statement)

    def create_factor(self, values: dict) -> EmissionFactor:
        factor = EmissionFactor(**values)
        self.db.add(factor)
        self.db.commit()
        self.db.refresh(factor)
        return factor

    def update_factor(self, factor: EmissionFactor, values: dict) -> EmissionFactor:
        for key, value in values.items():
            setattr(factor, key, value)
        self.db.add(factor)
        self.db.commit()
        self.db.refresh(factor)
        return factor

    def list_emission_records(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
    ) -> list[tuple[date, str, Decimal]]:
        statement = (
            select(
                CarbonEmissionRecord.activity_date,
                ActivityCategory.code,
                CarbonEmissionRecord.co2e_kg,
            )
            .join(DailyActivity, CarbonEmissionRecord.daily_activity_id == DailyActivity.id)
            .join(ActivityType, DailyActivity.activity_type_id == ActivityType.id)
            .join(ActivityCategory, ActivityType.category_id == ActivityCategory.id)
            .where(
                CarbonEmissionRecord.user_id == user.id,
                CarbonEmissionRecord.activity_date >= start_date,
                CarbonEmissionRecord.activity_date <= end_date,
            )
            .order_by(CarbonEmissionRecord.activity_date)
        )
        return [(row[0], row[1], row[2]) for row in self.db.execute(statement).all()]
