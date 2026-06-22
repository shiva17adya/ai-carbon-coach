from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status

from app.models.user import User
from app.repositories.ai_repository import AICoachRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.ai import AIRecommendationRead
from app.schemas.recommendation import RuleRecommendationRequest
from app.services.analytics_service import AnalyticsService

RULE_ENGINE_VERSION = "rule-engine-v1"
RULE_ENGINE_MODEL = "rule-engine"
TRANSPORTATION_THRESHOLD_PERCENT = Decimal("40")
FOOD_THRESHOLD_PERCENT = Decimal("50")
ELECTRICITY_THRESHOLD_PERCENT = Decimal("30")
ELECTRICITY_HIGH_CO2E_KG = Decimal("50")


class RecommendationEngineService:
    def __init__(self, ai: AICoachRepository, analytics: AnalyticsRepository) -> None:
        self.ai = ai
        self.analytics_service = AnalyticsService(analytics)

    def generate_rule_recommendations(
        self,
        *,
        user: User,
        payload: RuleRecommendationRequest,
    ) -> list[AIRecommendationRead]:
        start_date, end_date = self._resolve_window(payload.start_date, payload.end_date)
        rule_values = self.build_rule_values(user=user, start_date=start_date, end_date=end_date)
        rule_values = rule_values[: payload.max_recommendations]

        if not payload.store:
            return [
                AIRecommendationRead.model_validate(self._preview_recommendation(value))
                for value in rule_values
            ]

        stored = self.ai.create_recommendations(rule_values)
        return [AIRecommendationRead.model_validate(recommendation) for recommendation in stored]

    def build_rule_context(self, *, user: User, start_date: date, end_date: date) -> list[dict]:
        return [
            {
                "title": value["title"],
                "message": value["message"],
                "category": value["category"],
                "recommendation_type": value["recommendation_type"],
                "priority": value["priority"],
                "estimated_monthly_saving_kg": str(value["estimated_monthly_saving_kg"])
                if value["estimated_monthly_saving_kg"] is not None
                else None,
                "action_steps": value["action_steps"],
            }
            for value in self.build_rule_values(user=user, start_date=start_date, end_date=end_date)
        ]

    def build_rule_values(self, *, user: User, start_date: date, end_date: date) -> list[dict]:
        self._validate_date_range(start_date, end_date)
        dashboard = self.analytics_service.get_dashboard_overview(
            user=user,
            start_date=start_date,
            end_date=end_date,
            top_sources_limit=10,
        )
        total = dashboard.category_breakdown.total_co2e_kg
        categories = {item.category: item for item in dashboard.category_breakdown.categories}
        top_sources = {source.activity_type: source for source in dashboard.top_sources.sources}

        recommendations = []
        transportation = categories.get("transportation")
        if transportation and transportation.percentage > TRANSPORTATION_THRESHOLD_PERCENT:
            recommendations.append(
                self._recommendation_value(
                    user=user,
                    title="Use public transport for high-impact trips",
                    message=(
                        f"Transportation is {transportation.percentage}% of your footprint for this period. "
                        "Replacing a few car or bike trips with bus or metro travel can reduce your weekly emissions."
                    ),
                    category="transportation",
                    recommendation_type="substitution",
                    priority="high",
                    estimated_monthly_saving_kg=self._estimate_saving(transportation.co2e_kg, Decimal("0.20")),
                    action_steps=[
                        "Identify two recurring car or bike trips this week.",
                        "Try bus or metro for the highest-distance route.",
                        "Keep logging both options to compare the emissions difference.",
                    ],
                    input_snapshot={
                        "rule": "transportation_share_gt_40",
                        "transportation_percentage": str(transportation.percentage),
                        "period_total_co2e_kg": str(total),
                    },
                )
            )

        food = categories.get("food")
        if food and food.percentage > FOOD_THRESHOLD_PERCENT:
            recommendations.append(
                self._recommendation_value(
                    user=user,
                    title="Improve high-emission food choices",
                    message=(
                        f"Food is {food.percentage}% of your footprint for this period. "
                        "Reducing non-vegetarian meals and balancing them with vegetarian options can lower your footprint."
                    ),
                    category="food",
                    recommendation_type="habit_change",
                    priority="high",
                    estimated_monthly_saving_kg=self._estimate_saving(food.co2e_kg, Decimal("0.15")),
                    action_steps=[
                        "Replace one or two non-vegetarian meals with vegetarian meals this week.",
                        "Track dairy servings separately so patterns are visible.",
                        "Choose lower-impact meals on days with already high travel emissions.",
                    ],
                    input_snapshot={
                        "rule": "food_share_gt_50",
                        "food_percentage": str(food.percentage),
                        "period_total_co2e_kg": str(total),
                    },
                )
            )

        electricity_source = top_sources.get("electricity")
        energy = categories.get("energy")
        electricity_high = False
        if electricity_source and electricity_source.percentage >= ELECTRICITY_THRESHOLD_PERCENT:
            electricity_high = True
        if electricity_source and electricity_source.total_co2e_kg >= ELECTRICITY_HIGH_CO2E_KG:
            electricity_high = True

        if electricity_high and electricity_source:
            recommendations.append(
                self._recommendation_value(
                    user=user,
                    title="Cut high electricity emissions",
                    message=(
                        f"Electricity is one of your top sources at {electricity_source.total_co2e_kg} kg CO2e "
                        "in this period. Small efficiency habits can reduce this without changing your routine much."
                    ),
                    category="energy",
                    recommendation_type="efficiency",
                    priority="medium" if energy and energy.percentage < Decimal("50") else "high",
                    estimated_monthly_saving_kg=self._estimate_saving(electricity_source.total_co2e_kg, Decimal("0.10")),
                    action_steps=[
                        "Turn off standby devices when not in use.",
                        "Use AC at a moderate temperature and combine it with a fan when possible.",
                        "Shift heavy appliance use away from unnecessary repeat cycles.",
                    ],
                    input_snapshot={
                        "rule": "electricity_high",
                        "electricity_percentage": str(electricity_source.percentage),
                        "electricity_co2e_kg": str(electricity_source.total_co2e_kg),
                    },
                )
            )

        if not recommendations:
            recommendations.append(
                self._recommendation_value(
                    user=user,
                    title="Keep building consistent low-carbon habits",
                    message=(
                        "No single category crossed the rule thresholds in this period. "
                        "Keep logging consistently and focus on your largest source each week."
                    ),
                    category="general",
                    recommendation_type="planning",
                    priority="low",
                    estimated_monthly_saving_kg=None,
                    action_steps=[
                        "Log activities daily for more accurate coaching.",
                        "Review top sources weekly.",
                        "Set one small reduction target for the next seven days.",
                    ],
                    input_snapshot={
                        "rule": "no_threshold_crossed",
                        "period_total_co2e_kg": str(total),
                    },
                )
            )

        return recommendations

    def _recommendation_value(
        self,
        *,
        user: User,
        title: str,
        message: str,
        category: str,
        recommendation_type: str,
        priority: str,
        estimated_monthly_saving_kg: Decimal | None,
        action_steps: list[str],
        input_snapshot: dict,
    ) -> dict:
        return {
            "user_id": user.id,
            "title": title,
            "message": message,
            "category": category,
            "recommendation_type": recommendation_type,
            "priority": priority,
            "estimated_monthly_saving_kg": estimated_monthly_saving_kg,
            "action_steps": action_steps,
            "model_used": RULE_ENGINE_MODEL,
            "prompt_version": RULE_ENGINE_VERSION,
            "input_snapshot": input_snapshot,
        }

    def _estimate_saving(self, co2e_kg: Decimal, reduction_ratio: Decimal) -> Decimal:
        return (co2e_kg * reduction_ratio).quantize(Decimal("0.001"))

    def _resolve_window(self, start_date: date | None, end_date: date | None) -> tuple[date, date]:
        default_start, default_end = self.ai.default_window()
        start = start_date or default_start
        end = end_date or default_end
        self._validate_date_range(start, end)
        return start, end

    def _validate_date_range(self, start_date: date, end_date: date) -> None:
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date must be before or equal to end_date",
            )

    def _preview_recommendation(self, value: dict):
        from types import SimpleNamespace
        from uuid import uuid4
        from datetime import UTC, datetime

        preview = value.copy()
        preview.update(
            {
                "id": uuid4(),
                "accepted": False,
                "dismissed": False,
                "created_at": datetime.now(UTC),
            }
        )
        return SimpleNamespace(**preview)
