import json
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status

from app.core.config import settings
from app.models.ai import AIRecommendation
from app.models.user import User
from app.repositories.ai_repository import AICoachRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.ai import (
    AICoachOutput,
    AIRecommendationRead,
    GenerateRecommendationsRequest,
    WeeklyReportOutput,
    WeeklyReportRead,
    WeeklyReportRequest,
)
from app.services.analytics_service import AnalyticsService
from app.services.recommendation_engine_service import RecommendationEngineService

PROMPT_VERSION = "ai-coach-v1"

AI_COACH_SYSTEM_PROMPT = """
You are AI Carbon Coach, a practical sustainability advisor.
Use only the provided carbon data. Do not invent activity totals, emission factors, or goals.
Write in simple, encouraging language.
Prioritize recommendations that target the user's largest emission sources.
Every recommendation must be specific, measurable, realistic, and tied to a category.
When estimating savings, use the provided emission totals and keep estimates conservative.
Return only structured data matching the requested schema.
""".strip()

WEEKLY_REPORT_SYSTEM_PROMPT = """
You create concise weekly sustainability reports for a carbon tracking app.
Use only the provided user data. Do not invent missing activity history.
Summarize what changed, highlight wins, flag concerns, and suggest focus areas for next week.
Keep the tone supportive and practical.
Return only structured data matching the requested schema.
""".strip()


class AICoachService:
    def __init__(self, ai: AICoachRepository, analytics: AnalyticsRepository) -> None:
        self.ai = ai
        self.analytics = analytics
        self.analytics_service = AnalyticsService(analytics)

    def generate_recommendations(
        self,
        *,
        user: User,
        payload: GenerateRecommendationsRequest,
    ) -> list[AIRecommendation]:
        start_date, end_date = self._resolve_window(payload.start_date, payload.end_date)
        context = self._build_context(user=user, start_date=start_date, end_date=end_date)
        output = self._call_openai_structured(
            system_prompt=AI_COACH_SYSTEM_PROMPT,
            user_payload={
                "task": "Generate personalized carbon reduction recommendations.",
                "max_recommendations": payload.max_recommendations,
                "context": context,
            },
            response_model=AICoachOutput,
        )

        values = [
            {
                "user_id": user.id,
                "title": item.title,
                "message": item.message,
                "category": item.category,
                "recommendation_type": item.recommendation_type,
                "priority": item.priority,
                "estimated_monthly_saving_kg": item.estimated_monthly_saving_kg,
                "action_steps": item.action_steps,
                "model_used": settings.OPENAI_MODEL,
                "prompt_version": PROMPT_VERSION,
                "input_snapshot": context,
            }
            for item in output.recommendations[: payload.max_recommendations]
        ]
        return self.ai.create_recommendations(values)

    def list_recommendations(self, user: User, include_dismissed: bool = False) -> list[AIRecommendation]:
        return self.ai.list_recommendations(user, include_dismissed)

    def accept_recommendation(self, user: User, recommendation_id: UUID) -> AIRecommendation:
        recommendation = self._get_recommendation(user, recommendation_id)
        return self.ai.update_recommendation(
            recommendation,
            {"accepted": True, "dismissed": False, "accepted_at": self._now()},
        )

    def dismiss_recommendation(self, user: User, recommendation_id: UUID) -> AIRecommendation:
        recommendation = self._get_recommendation(user, recommendation_id)
        return self.ai.update_recommendation(
            recommendation,
            {"dismissed": True, "accepted": False, "dismissed_at": self._now()},
        )

    def generate_weekly_report(self, *, user: User, payload: WeeklyReportRequest) -> WeeklyReportRead:
        week_start = payload.week_start_date - timedelta(days=payload.week_start_date.weekday())
        week_end = week_start + timedelta(days=6)
        context = self._build_context(user=user, start_date=week_start, end_date=week_end)
        output = self._call_openai_structured(
            system_prompt=WEEKLY_REPORT_SYSTEM_PROMPT,
            user_payload={
                "task": "Generate a weekly sustainability report.",
                "context": context,
            },
            response_model=WeeklyReportOutput,
        )
        report = self.ai.create_weekly_report(
            {
                "user_id": user.id,
                "week_start_date": week_start,
                "week_end_date": week_end,
                "summary": output.summary,
                "wins": output.wins,
                "concerns": output.concerns,
                "next_week_focus": output.next_week_focus,
                "total_co2e_kg": Decimal(str(context["period_summary"]["total_co2e_kg"])),
                "model_used": settings.OPENAI_MODEL,
                "prompt_version": PROMPT_VERSION,
                "input_snapshot": context,
            }
        )
        return WeeklyReportRead.model_validate(report)

    def list_weekly_reports(self, user: User) -> list[WeeklyReportRead]:
        return [WeeklyReportRead.model_validate(report) for report in self.ai.list_weekly_reports(user)]

    def _build_context(self, *, user: User, start_date: date, end_date: date) -> dict:
        period = self.analytics_service.get_dashboard_overview(
            user=user,
            start_date=start_date,
            end_date=end_date,
            top_sources_limit=5,
        )
        activities = self.ai.list_recent_activities(
            user=user,
            start_date=start_date,
            end_date=end_date,
            limit=settings.AI_COACH_MAX_ACTIVITIES,
        )
        goals = self.ai.list_active_goals(user)
        rule_recommendations = RecommendationEngineService(self.ai, self.analytics).build_rule_context(
            user=user,
            start_date=start_date,
            end_date=end_date,
        )

        return {
            "user": {
                "id": str(user.id),
                "email_domain": user.email.split("@")[-1],
            },
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
            "period_summary": {
                "total_co2e_kg": str(period.category_breakdown.total_co2e_kg),
                "categories": [
                    {
                        "category": item.category,
                        "co2e_kg": str(item.co2e_kg),
                        "percentage": str(item.percentage),
                    }
                    for item in period.category_breakdown.categories
                ],
            },
            "top_sources": [
                {
                    "activity_type": source.activity_type,
                    "category": source.category,
                    "total_co2e_kg": str(source.total_co2e_kg),
                    "activity_count": source.activity_count,
                    "percentage": str(source.percentage),
                }
                for source in period.top_sources.sources
            ],
            "recent_activities": [
                {
                    "date": activity.activity_date.isoformat(),
                    "activity_type": activity.activity_type.code,
                    "category": activity.activity_type.category.code,
                    "quantity": str(activity.quantity),
                    "unit": activity.unit,
                    "co2e_kg": str(activity.emission_record.co2e_kg) if activity.emission_record else None,
                }
                for activity in activities
            ],
            "active_goals": [
                {
                    "title": goal.title,
                    "goal_type": goal.goal_type,
                    "category": goal.category,
                    "target_reduction_kg": str(goal.target_reduction_kg) if goal.target_reduction_kg else None,
                    "target_reduction_percent": str(goal.target_reduction_percent)
                    if goal.target_reduction_percent
                    else None,
                    "target_start_date": goal.target_start_date.isoformat(),
                    "target_end_date": goal.target_end_date.isoformat(),
                }
                for goal in goals
            ],
            "rule_recommendations": rule_recommendations,
        }

    def _call_openai_structured(self, *, system_prompt: str, user_payload: dict, response_model):
        if not settings.OPENAI_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OPENAI_API_KEY is not configured",
            )
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OpenAI SDK is not installed. Run pip install -r requirements.txt",
            ) from exc

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        completion = client.chat.completions.parse(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, separators=(",", ":"))},
            ],
            response_format=response_model,
        )
        parsed = completion.choices[0].message.parsed
        if parsed is None:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="AI response was empty")
        return parsed

    def _get_recommendation(self, user: User, recommendation_id: UUID) -> AIRecommendation:
        recommendation = self.ai.get_recommendation(user, recommendation_id)
        if recommendation is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")
        return recommendation

    def _resolve_window(self, start_date: date | None, end_date: date | None) -> tuple[date, date]:
        default_start, default_end = self.ai.default_window()
        start = start_date or default_start
        end = end_date or default_end
        if start > end:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date must be before or equal to end_date",
            )
        return start, end

    def _now(self):
        from datetime import UTC, datetime

        return datetime.now(UTC)
