from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status

from app.models.activity import EmissionFactor
from app.models.user import User
from app.repositories.emission_repository import EmissionRepository
from app.schemas.activity import ACTIVITY_TYPE_UNITS
from app.schemas.emission import (
    CategoryEmissionRead,
    EmissionFactorCreate,
    EmissionFactorRead,
    EmissionFactorUpdate,
    EmissionSeriesResponse,
    PeriodEmissionRead,
)

CO2E_QUANTIZE = Decimal("0.001")
PERCENT_QUANTIZE = Decimal("0.01")
CATEGORIES = ("transportation", "food", "energy")


class CarbonCalculationService:
    def __init__(self, emissions: EmissionRepository) -> None:
        self.emissions = emissions

    def calculate_activity_emission(self, quantity: Decimal, factor_kg_co2e: Decimal) -> Decimal:
        return (quantity * factor_kg_co2e).quantize(CO2E_QUANTIZE, rounding=ROUND_HALF_UP)

    def list_emission_factors(
        self,
        *,
        activity_type: str | None = None,
        category: str | None = None,
        active_only: bool = True,
    ) -> list[EmissionFactorRead]:
        return [
            self._factor_to_read_model(factor)
            for factor in self.emissions.list_factors(
                activity_type=activity_type,
                category=category,
                active_only=active_only,
            )
        ]

    def create_emission_factor(self, payload: EmissionFactorCreate) -> EmissionFactorRead:
        activity_type = self.emissions.get_activity_type_by_code(payload.activity_type)
        if activity_type is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity type not found")
        self._validate_factor_unit(activity_type.code, payload.unit)

        values = payload.model_dump(exclude={"activity_type"})
        values["activity_type_id"] = activity_type.id
        factor = self.emissions.create_factor(values)
        loaded_factor = self.emissions.get_factor(factor.id)
        if loaded_factor is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emission factor not found")
        return self._factor_to_read_model(loaded_factor)

    def update_emission_factor(self, factor_id: UUID, payload: EmissionFactorUpdate) -> EmissionFactorRead:
        factor = self.emissions.get_factor(factor_id)
        if factor is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emission factor not found")

        values = payload.model_dump(exclude_unset=True)
        valid_from = values.get("valid_from", factor.valid_from)
        valid_to = values.get("valid_to", factor.valid_to)
        if valid_to is not None and valid_to < valid_from:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="valid_to must be after or equal to valid_from",
            )
        if not values:
            return self._factor_to_read_model(factor)
        return self._factor_to_read_model(self.emissions.update_factor(factor, values))

    def get_daily_emissions(self, *, user: User, target_date: date) -> PeriodEmissionRead:
        return self._build_period(user=user, period_start=target_date, period_end=target_date)

    def get_weekly_emissions(self, *, user: User, week_start: date) -> PeriodEmissionRead:
        start = week_start - timedelta(days=week_start.weekday())
        return self._build_period(user=user, period_start=start, period_end=start + timedelta(days=6))

    def get_monthly_emissions(self, *, user: User, year: int, month: int) -> PeriodEmissionRead:
        if month < 1 or month > 12:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="month must be 1-12")
        start = date(year, month, 1)
        end = date(year, month, monthrange(year, month)[1])
        return self._build_period(user=user, period_start=start, period_end=end)

    def get_emission_series(
        self,
        *,
        user: User,
        granularity: str,
        start_date: date,
        end_date: date,
    ) -> EmissionSeriesResponse:
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date must be before or equal to end_date",
            )

        periods: list[tuple[date, date]] = []
        cursor = start_date
        while cursor <= end_date:
            if granularity == "daily":
                period_start = cursor
                period_end = cursor
                cursor += timedelta(days=1)
            elif granularity == "weekly":
                period_start = cursor - timedelta(days=cursor.weekday())
                period_end = min(period_start + timedelta(days=6), end_date)
                cursor = period_end + timedelta(days=1)
            elif granularity == "monthly":
                period_start = date(cursor.year, cursor.month, 1)
                period_end = min(date(cursor.year, cursor.month, monthrange(cursor.year, cursor.month)[1]), end_date)
                cursor = period_end + timedelta(days=1)
            else:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid granularity")

            if not periods or periods[-1] != (period_start, period_end):
                periods.append((max(period_start, start_date), period_end))

        return EmissionSeriesResponse(
            granularity=granularity,
            items=[
                self._build_period(user=user, period_start=period_start, period_end=period_end)
                for period_start, period_end in periods
            ],
        )

    def _build_period(self, *, user: User, period_start: date, period_end: date) -> PeriodEmissionRead:
        records = self.emissions.list_emission_records(user=user, start_date=period_start, end_date=period_end)
        totals = {category: Decimal("0") for category in CATEGORIES}
        for _, category, co2e_kg in records:
            totals[category] = totals.get(category, Decimal("0")) + Decimal(co2e_kg)

        total = sum(totals.values(), Decimal("0")).quantize(CO2E_QUANTIZE)
        category_reads = []
        for category in CATEGORIES:
            value = totals[category].quantize(CO2E_QUANTIZE)
            percentage = Decimal("0.00")
            if total > 0:
                percentage = ((value / total) * Decimal("100")).quantize(PERCENT_QUANTIZE, rounding=ROUND_HALF_UP)
            category_reads.append(CategoryEmissionRead(category=category, co2e_kg=value, percentage=percentage))

        return PeriodEmissionRead(
            period_start=period_start,
            period_end=period_end,
            total_co2e_kg=total,
            transportation_co2e_kg=totals["transportation"].quantize(CO2E_QUANTIZE),
            food_co2e_kg=totals["food"].quantize(CO2E_QUANTIZE),
            energy_co2e_kg=totals["energy"].quantize(CO2E_QUANTIZE),
            activity_count=len(records),
            categories=category_reads,
        )

    def _validate_factor_unit(self, activity_type_code: str, unit: str) -> None:
        expected_unit = ACTIVITY_TYPE_UNITS.get(activity_type_code)
        if expected_unit is not None and unit != expected_unit:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{activity_type_code} emission factors must use {expected_unit}",
            )

    def _factor_to_read_model(self, factor: EmissionFactor) -> EmissionFactorRead:
        return EmissionFactorRead(
            id=factor.id,
            activity_type=factor.activity_type.code,
            category=factor.activity_type.category.code,
            unit=factor.unit,
            factor_kg_co2e=factor.factor_kg_co2e,
            source=factor.source,
            region=factor.region,
            valid_from=factor.valid_from,
            valid_to=factor.valid_to,
            is_active=factor.is_active,
        )
