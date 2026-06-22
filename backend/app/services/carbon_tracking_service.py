from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status

from app.models.activity import ActivityType, DailyActivity
from app.models.user import User
from app.repositories.activity_repository import ActivityRepository
from app.schemas.activity import (
    ACTIVITY_TYPE_UNITS,
    ActivityCreate,
    ActivityListResponse,
    ActivityRead,
    ActivitySummaryRead,
    ActivityTypeRead,
    ActivityUpdate,
)

CO2E_QUANTIZE = Decimal("0.001")


class CarbonTrackingService:
    def __init__(self, activities: ActivityRepository) -> None:
        self.activities = activities

    def list_activity_types(self) -> list[ActivityTypeRead]:
        return [
            ActivityTypeRead(
                id=activity_type.id,
                code=activity_type.code,
                name=activity_type.name,
                default_unit=activity_type.default_unit,
                category_code=activity_type.category.code,
                category_name=activity_type.category.name,
            )
            for activity_type in self.activities.list_activity_types()
        ]

    def create_activity(self, user: User, payload: ActivityCreate) -> ActivityRead:
        activity_type = self._get_activity_type(payload.activity_type)
        unit = payload.unit or activity_type.default_unit
        self._validate_unit(activity_type, unit)

        values = {
            "activity_type_id": activity_type.id,
            "activity_date": payload.activity_date,
            "quantity": payload.quantity,
            "unit": unit,
            "notes": payload.notes,
            "metadata_": payload.metadata,
        }

        try:
            activity = self.activities.create_activity(user, values)
            self._recalculate_emission(activity)
            activity = self.activities.commit_and_refresh(activity)
            loaded_activity = self.activities.get_activity_for_user(user, activity.id)
            if loaded_activity is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
            return self._to_read_model(loaded_activity)
        except Exception:
            self.activities.rollback()
            raise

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
    ) -> ActivityListResponse:
        if start_date is not None and end_date is not None and start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date must be before or equal to end_date",
            )

        activities, total = self.activities.list_activities(
            user=user,
            category=category,
            activity_type=activity_type,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
        return ActivityListResponse(items=[self._to_read_model(activity) for activity in activities], total=total)

    def get_activity(self, user: User, activity_id: UUID) -> ActivityRead:
        activity = self.activities.get_activity_for_user(user, activity_id)
        if activity is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
        return self._to_read_model(activity)

    def update_activity(self, user: User, activity_id: UUID, payload: ActivityUpdate) -> ActivityRead:
        activity = self.activities.get_activity_for_user(user, activity_id)
        if activity is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")

        values = payload.model_dump(exclude_unset=True)
        if "metadata" in values:
            values["metadata_"] = values.pop("metadata")

        if "activity_type" in values:
            activity_type = self._get_activity_type(values.pop("activity_type"))
            values["activity_type_id"] = activity_type.id
            if "unit" not in values:
                values["unit"] = activity_type.default_unit
        else:
            activity_type = activity.activity_type

        unit = values.get("unit", activity.unit)
        self._validate_unit(activity_type, unit)

        try:
            activity = self.activities.update_activity(activity, values)
            self._recalculate_emission(activity)
            activity = self.activities.commit_and_refresh(activity)
            loaded_activity = self.activities.get_activity_for_user(user, activity.id)
            if loaded_activity is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
            return self._to_read_model(loaded_activity)
        except Exception:
            self.activities.rollback()
            raise

    def delete_activity(self, user: User, activity_id: UUID) -> None:
        activity = self.activities.get_activity_for_user(user, activity_id)
        if activity is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
        self.activities.delete_activity(activity)

    def get_summary(
        self,
        *,
        user: User,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> ActivitySummaryRead:
        if start_date is not None and end_date is not None and start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date must be before or equal to end_date",
            )
        summary = self.activities.get_summary(user=user, start_date=start_date, end_date=end_date)
        return ActivitySummaryRead(**summary)

    def _get_activity_type(self, activity_type_code: str) -> ActivityType:
        activity_type = self.activities.get_activity_type_by_code(activity_type_code)
        if activity_type is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity type not found")
        return activity_type

    def _validate_unit(self, activity_type: ActivityType, unit: str) -> None:
        expected_unit = ACTIVITY_TYPE_UNITS.get(activity_type.code, activity_type.default_unit)
        if unit != expected_unit:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{activity_type.code} must be logged in {expected_unit}",
            )

    def _recalculate_emission(self, activity: DailyActivity) -> None:
        emission_factor = self.activities.get_emission_factor(
            activity_type_id=activity.activity_type_id,
            unit=activity.unit,
            activity_date=activity.activity_date,
        )
        if emission_factor is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No active emission factor found for this activity",
            )

        co2e_kg = (activity.quantity * emission_factor.factor_kg_co2e).quantize(
            CO2E_QUANTIZE,
            rounding=ROUND_HALF_UP,
        )
        self.activities.upsert_emission_record(
            activity=activity,
            emission_factor=emission_factor,
            co2e_kg=co2e_kg,
        )

    def _to_read_model(self, activity: DailyActivity) -> ActivityRead:
        emission_record = activity.emission_record
        return ActivityRead(
            id=activity.id,
            activity_type=activity.activity_type.code,
            category=activity.activity_type.category.code,
            activity_date=activity.activity_date,
            quantity=activity.quantity,
            unit=activity.unit,
            notes=activity.notes,
            metadata=activity.metadata_,
            co2e_kg=emission_record.co2e_kg if emission_record else None,
            emission_factor=emission_record.factor_kg_co2e if emission_record else None,
            created_at=activity.created_at,
            updated_at=activity.updated_at,
        )
