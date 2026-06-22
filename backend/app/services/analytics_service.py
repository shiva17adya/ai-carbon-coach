from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, status

from app.models.user import User
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    CategoryBreakdownItem,
    CategoryBreakdownResponse,
    DashboardAnalyticsResponse,
    FootprintDataPoint,
    FootprintSeriesResponse,
    ReductionProgressResponse,
    TopEmissionSource,
    TopEmissionSourcesResponse,
)

CO2E_QUANTIZE = Decimal("0.001")
PERCENT_QUANTIZE = Decimal("0.01")
CATEGORIES = ("transportation", "food", "energy")
MAX_RANGE_DAYS = 370


class AnalyticsService:
    def __init__(self, analytics: AnalyticsRepository) -> None:
        self.analytics = analytics

    def get_daily_footprint(self, *, user: User, start_date: date, end_date: date) -> FootprintSeriesResponse:
        self._validate_date_range(start_date, end_date)
        return self._build_series(user=user, start_date=start_date, end_date=end_date, granularity="daily")

    def get_weekly_footprint(self, *, user: User, start_date: date, end_date: date) -> FootprintSeriesResponse:
        self._validate_date_range(start_date, end_date)
        return self._build_series(user=user, start_date=start_date, end_date=end_date, granularity="weekly")

    def get_monthly_footprint(self, *, user: User, start_date: date, end_date: date) -> FootprintSeriesResponse:
        self._validate_date_range(start_date, end_date)
        return self._build_series(user=user, start_date=start_date, end_date=end_date, granularity="monthly")

    def get_category_breakdown(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
    ) -> CategoryBreakdownResponse:
        self._validate_date_range(start_date, end_date)
        rows = self.analytics.aggregate_by_category(user=user, start_date=start_date, end_date=end_date)
        totals = {category: Decimal("0") for category in CATEGORIES}
        for category, co2e_kg, _ in rows:
            totals[category] = co2e_kg

        total = sum(totals.values(), Decimal("0")).quantize(CO2E_QUANTIZE)
        categories = [
            CategoryBreakdownItem(
                category=category,
                co2e_kg=totals[category].quantize(CO2E_QUANTIZE),
                percentage=self._percentage(totals[category], total),
            )
            for category in CATEGORIES
        ]
        return CategoryBreakdownResponse(
            start_date=start_date,
            end_date=end_date,
            total_co2e_kg=total,
            categories=categories,
        )

    def get_top_sources(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
        limit: int,
    ) -> TopEmissionSourcesResponse:
        self._validate_date_range(start_date, end_date)
        total = self.analytics.total_emissions(user=user, start_date=start_date, end_date=end_date).quantize(
            CO2E_QUANTIZE
        )
        rows = self.analytics.aggregate_top_sources(
            user=user,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
        )
        sources = [
            TopEmissionSource(
                activity_type=activity_type,
                activity_name=activity_name,
                category=category,
                total_co2e_kg=co2e_kg.quantize(CO2E_QUANTIZE),
                activity_count=activity_count,
                percentage=self._percentage(co2e_kg, total),
            )
            for activity_type, activity_name, category, co2e_kg, activity_count in rows
        ]
        return TopEmissionSourcesResponse(
            start_date=start_date,
            end_date=end_date,
            total_co2e_kg=total,
            sources=sources,
        )

    def get_reduction_progress(
        self,
        *,
        user: User,
        baseline_start_date: date,
        baseline_end_date: date,
        current_start_date: date,
        current_end_date: date,
        target_reduction_percent: Decimal,
    ) -> ReductionProgressResponse:
        self._validate_date_range(baseline_start_date, baseline_end_date)
        self._validate_date_range(current_start_date, current_end_date)

        baseline = self.analytics.total_emissions(
            user=user,
            start_date=baseline_start_date,
            end_date=baseline_end_date,
        ).quantize(CO2E_QUANTIZE)
        current = self.analytics.total_emissions(
            user=user,
            start_date=current_start_date,
            end_date=current_end_date,
        ).quantize(CO2E_QUANTIZE)

        reduction_kg = (baseline - current).quantize(CO2E_QUANTIZE)
        reduction_percent = Decimal("0.00")
        if baseline > 0:
            reduction_percent = ((reduction_kg / baseline) * Decimal("100")).quantize(
                PERCENT_QUANTIZE,
                rounding=ROUND_HALF_UP,
            )

        target_reduction_kg = ((baseline * target_reduction_percent) / Decimal("100")).quantize(
            CO2E_QUANTIZE,
            rounding=ROUND_HALF_UP,
        )
        completion_percent = Decimal("0.00")
        if target_reduction_kg > 0:
            completion_percent = ((reduction_kg / target_reduction_kg) * Decimal("100")).quantize(
                PERCENT_QUANTIZE,
                rounding=ROUND_HALF_UP,
            )
        completion_percent = max(Decimal("0.00"), min(completion_percent, Decimal("100.00")))

        status_value = "on_track" if reduction_percent >= target_reduction_percent else "behind"
        if baseline == 0:
            status_value = "no_baseline"
        elif reduction_kg < 0:
            status_value = "increased"

        return ReductionProgressResponse(
            baseline_start_date=baseline_start_date,
            baseline_end_date=baseline_end_date,
            current_start_date=current_start_date,
            current_end_date=current_end_date,
            baseline_co2e_kg=baseline,
            current_co2e_kg=current,
            reduction_kg=reduction_kg,
            reduction_percent=reduction_percent,
            target_reduction_percent=target_reduction_percent,
            target_reduction_kg=target_reduction_kg,
            completion_percent=completion_percent,
            status=status_value,
        )

    def get_dashboard_overview(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
        top_sources_limit: int,
    ) -> DashboardAnalyticsResponse:
        return DashboardAnalyticsResponse(
            daily=self.get_daily_footprint(user=user, start_date=start_date, end_date=end_date),
            weekly=self.get_weekly_footprint(user=user, start_date=start_date, end_date=end_date),
            monthly=self.get_monthly_footprint(user=user, start_date=start_date, end_date=end_date),
            category_breakdown=self.get_category_breakdown(user=user, start_date=start_date, end_date=end_date),
            top_sources=self.get_top_sources(
                user=user,
                start_date=start_date,
                end_date=end_date,
                limit=top_sources_limit,
            ),
        )

    def _build_series(
        self,
        *,
        user: User,
        start_date: date,
        end_date: date,
        granularity: str,
    ) -> FootprintSeriesResponse:
        periods = self._periods(start_date=start_date, end_date=end_date, granularity=granularity)
        rows = self.analytics.aggregate_by_day_and_category(user=user, start_date=start_date, end_date=end_date)

        buckets = {
            period_start: {
                "period_end": period_end,
                "totals": {category: Decimal("0") for category in CATEGORIES},
                "activity_count": 0,
            }
            for period_start, period_end in periods
        }

        for activity_date, category, co2e_kg, activity_count in rows:
            period_start = self._bucket_start_for_date(activity_date, periods)
            bucket = buckets.get(period_start)
            if bucket is None:
                continue
            bucket["totals"][category] = bucket["totals"].get(category, Decimal("0")) + co2e_kg
            bucket["activity_count"] = int(bucket["activity_count"]) + activity_count

        points = []
        for period_start, period_end in periods:
            bucket = buckets[period_start]
            totals = bucket["totals"]
            total = sum(totals.values(), Decimal("0")).quantize(CO2E_QUANTIZE)
            points.append(
                FootprintDataPoint(
                    period_start=period_start,
                    period_end=period_end,
                    total_co2e_kg=total,
                    transportation_co2e_kg=totals["transportation"].quantize(CO2E_QUANTIZE),
                    food_co2e_kg=totals["food"].quantize(CO2E_QUANTIZE),
                    energy_co2e_kg=totals["energy"].quantize(CO2E_QUANTIZE),
                    activity_count=int(bucket["activity_count"]),
                )
            )

        return FootprintSeriesResponse(
            granularity=granularity,
            start_date=start_date,
            end_date=end_date,
            points=points,
        )

    def _periods(self, *, start_date: date, end_date: date, granularity: str) -> list[tuple[date, date]]:
        periods = []
        cursor = start_date
        while cursor <= end_date:
            if granularity == "daily":
                period_start = cursor
                period_end = cursor
                cursor += timedelta(days=1)
            elif granularity == "weekly":
                calendar_week_start = cursor - timedelta(days=cursor.weekday())
                period_start = max(calendar_week_start, start_date)
                period_end = min(calendar_week_start + timedelta(days=6), end_date)
                cursor = period_end + timedelta(days=1)
            elif granularity == "monthly":
                period_start = date(cursor.year, cursor.month, 1)
                period_start = max(period_start, start_date)
                period_end = min(date(cursor.year, cursor.month, monthrange(cursor.year, cursor.month)[1]), end_date)
                cursor = period_end + timedelta(days=1)
            else:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid granularity")
            periods.append((period_start, period_end))
        return periods

    def _bucket_start_for_date(self, target_date: date, periods: list[tuple[date, date]]) -> date | None:
        for period_start, period_end in periods:
            if period_start <= target_date <= period_end:
                return period_start
        return None

    def _validate_date_range(self, start_date: date, end_date: date) -> None:
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date must be before or equal to end_date",
            )
        if (end_date - start_date).days > MAX_RANGE_DAYS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Date range cannot exceed {MAX_RANGE_DAYS} days",
            )

    def _percentage(self, value: Decimal, total: Decimal) -> Decimal:
        if total <= 0:
            return Decimal("0.00")
        return ((value / total) * Decimal("100")).quantize(PERCENT_QUANTIZE, rounding=ROUND_HALF_UP)
