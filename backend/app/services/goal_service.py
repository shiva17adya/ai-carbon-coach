from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status

from app.models.goal import Goal
from app.models.user import User
from app.repositories.goal_repository import GoalRepository
from app.schemas.goal import GoalCreate, GoalProgressRead, GoalRead, GoalUpdate, percent


class GoalService:
    def __init__(self, goals: GoalRepository) -> None:
        self.goals = goals

    def create_goal(self, user: User, payload: GoalCreate) -> Goal:
        return self.goals.create(user, payload.model_dump())

    def list_goals(self, user: User, status_filter: str | None = None) -> list[Goal]:
        return self.goals.list_for_user(user, status_filter)

    def get_goal(self, user: User, goal_id: UUID) -> Goal:
        goal = self.goals.get_for_user(user, goal_id)
        if goal is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")
        return goal

    def update_goal(self, user: User, goal_id: UUID, payload: GoalUpdate) -> Goal:
        goal = self.get_goal(user, goal_id)
        values = payload.model_dump(exclude_unset=True)
        if not values:
            return goal
        return self.goals.update(goal, values)

    def delete_goal(self, user: User, goal_id: UUID) -> None:
        self.goals.delete(self.get_goal(user, goal_id))

    def get_progress(self, user: User, goal_id: UUID) -> GoalProgressRead:
        goal = self.get_goal(user, goal_id)
        category = goal.category if goal.goal_type == "category_reduction" else None
        baseline = self.goals.total_emissions(
            user=user,
            start_date=goal.baseline_start_date,
            end_date=goal.baseline_end_date,
            category=category,
        ).quantize(Decimal("0.001"))
        current = self.goals.total_emissions(
            user=user,
            start_date=goal.target_start_date,
            end_date=goal.target_end_date,
            category=category,
        ).quantize(Decimal("0.001"))
        reduction = (baseline - current).quantize(Decimal("0.001"))
        reduction_percent = percent(reduction, baseline)

        target_kg = goal.target_reduction_kg
        if target_kg is None and goal.target_reduction_percent is not None:
            target_kg = ((baseline * goal.target_reduction_percent) / Decimal("100")).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP
            )

        completion = Decimal("0.00")
        if target_kg is not None and target_kg > 0:
            completion = ((reduction / target_kg) * Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        completion = max(Decimal("0.00"), min(completion, Decimal("100.00")))

        progress_status = "on_track"
        if baseline <= 0:
            progress_status = "no_baseline"
        elif reduction < 0:
            progress_status = "increased"
        elif completion < 100:
            progress_status = "in_progress"

        return GoalProgressRead(
            goal=GoalRead.model_validate(goal),
            baseline_co2e_kg=baseline,
            current_co2e_kg=current,
            reduction_kg=reduction,
            reduction_percent=reduction_percent,
            target_reduction_kg=target_kg,
            target_reduction_percent=goal.target_reduction_percent,
            completion_percent=completion,
            status=progress_status,
        )
