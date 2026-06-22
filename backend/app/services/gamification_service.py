from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from app.models.gamification import UserAchievement, UserBadge
from app.models.user import User
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    GamificationEvaluationRead,
    GamificationSummaryRead,
    GreenPointTransactionRead,
    UserAchievementRead,
    UserBadgeRead,
    UserStreakRead,
)


class GamificationService:
    def __init__(self, gamification: GamificationRepository) -> None:
        self.gamification = gamification

    def get_summary(self, user: User) -> GamificationSummaryRead:
        return GamificationSummaryRead(
            total_points=self.gamification.total_points(user),
            badges=[UserBadgeRead.model_validate(user_badge) for user_badge in self.gamification.list_user_badges(user)],
            achievements=[
                UserAchievementRead.model_validate(user_achievement)
                for user_achievement in self.gamification.list_user_achievements(user)
            ],
            streaks=[UserStreakRead.model_validate(streak) for streak in self.gamification.list_user_streaks(user)],
        )

    def list_points(self, user: User, limit: int, offset: int) -> list[GreenPointTransactionRead]:
        return [
            GreenPointTransactionRead.model_validate(transaction)
            for transaction in self.gamification.list_point_transactions(user, limit, offset)
        ]

    def evaluate(self, user: User) -> GamificationEvaluationRead:
        newly_awarded_badges: list[UserBadge] = []
        newly_completed_achievements: list[UserAchievement] = []
        points_before = self.gamification.total_points(user)

        logging_dates = self.gamification.logging_dates(user)
        daily_totals = self.gamification.daily_emission_totals(user)

        logging_current, logging_longest, logging_last = self._logging_streak(logging_dates)
        reduction_current, reduction_longest, reduction_last = self._reduction_streak(daily_totals)
        saved_kg = self._saved_kg(daily_totals)

        self.gamification.upsert_streak(
            user=user,
            streak_type="logging",
            current=logging_current,
            longest=logging_longest,
            last_date=logging_last,
        )
        self.gamification.upsert_streak(
            user=user,
            streak_type="reduction",
            current=reduction_current,
            longest=reduction_longest,
            last_date=reduction_last,
        )

        self._evaluate_achievement(
            user=user,
            code="logging_streak_7",
            progress=Decimal(logging_longest),
            target=Decimal("7"),
            newly_completed=newly_completed_achievements,
        )
        self._evaluate_achievement(
            user=user,
            code="reduction_streak_30",
            progress=Decimal(reduction_longest),
            target=Decimal("30"),
            newly_completed=newly_completed_achievements,
        )
        self._evaluate_achievement(
            user=user,
            code="co2_saved_100kg",
            progress=saved_kg,
            target=Decimal("100"),
            newly_completed=newly_completed_achievements,
        )

        self._award_badge_if_qualified(
            user=user,
            code="seven_day_logger",
            qualified=logging_longest >= 7,
            newly_awarded=newly_awarded_badges,
        )
        self._award_badge_if_qualified(
            user=user,
            code="thirty_day_reducer",
            qualified=reduction_longest >= 30,
            newly_awarded=newly_awarded_badges,
        )
        self._award_badge_if_qualified(
            user=user,
            code="hundred_kg_saved",
            qualified=saved_kg >= Decimal("100"),
            newly_awarded=newly_awarded_badges,
        )

        self.gamification.commit()
        points_after = self.gamification.total_points(user)

        for item in newly_awarded_badges:
            self.gamification.refresh(item)
        for item in newly_completed_achievements:
            self.gamification.refresh(item)

        return GamificationEvaluationRead(
            summary=self.get_summary(user),
            newly_awarded_badges=[UserBadgeRead.model_validate(user_badge) for user_badge in newly_awarded_badges],
            newly_completed_achievements=[
                UserAchievementRead.model_validate(user_achievement)
                for user_achievement in newly_completed_achievements
            ],
            points_awarded=points_after - points_before,
        )

    def _evaluate_achievement(
        self,
        *,
        user: User,
        code: str,
        progress: Decimal,
        target: Decimal,
        newly_completed: list[UserAchievement],
    ) -> None:
        achievement = self.gamification.get_achievement_by_code(code)
        if achievement is None:
            return
        percent = Decimal("0.00")
        if target > 0:
            percent = ((progress / target) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        percent = max(Decimal("0.00"), min(percent, Decimal("100.00")))
        user_achievement, completed_now = self.gamification.upsert_achievement_progress(
            user=user,
            achievement=achievement,
            progress_value=progress.quantize(Decimal("0.001")),
            target_value=target,
            progress_percent=percent,
            completed=progress >= target,
        )
        if completed_now:
            newly_completed.append(user_achievement)

    def _award_badge_if_qualified(
        self,
        *,
        user: User,
        code: str,
        qualified: bool,
        newly_awarded: list[UserBadge],
    ) -> None:
        if not qualified:
            return
        badge = self.gamification.get_badge_by_code(code)
        if badge is None:
            return
        user_badge = self.gamification.award_badge(user, badge)
        if user_badge is not None:
            newly_awarded.append(user_badge)

    def _logging_streak(self, logging_dates: list[date]) -> tuple[int, int, date | None]:
        if not logging_dates:
            return 0, 0, None
        longest = 1
        current_run = 1
        last_date = logging_dates[0]
        for current_date in logging_dates[1:]:
            if current_date == last_date + timedelta(days=1):
                current_run += 1
            else:
                current_run = 1
            longest = max(longest, current_run)
            last_date = current_date

        current = 1
        for index in range(len(logging_dates) - 1, 0, -1):
            if logging_dates[index] == logging_dates[index - 1] + timedelta(days=1):
                current += 1
            else:
                break
        return current, longest, logging_dates[-1]

    def _reduction_streak(self, daily_totals: list[tuple[date, Decimal]]) -> tuple[int, int, date | None]:
        if len(daily_totals) < 2:
            return 0, 0, daily_totals[-1][0] if daily_totals else None

        longest = 0
        current_run = 0
        for index in range(1, len(daily_totals)):
            previous_date, previous_total = daily_totals[index - 1]
            current_date, current_total = daily_totals[index]
            if current_date == previous_date + timedelta(days=1) and current_total < previous_total:
                current_run += 1
            else:
                current_run = 0
            longest = max(longest, current_run)

        current = 0
        for index in range(len(daily_totals) - 1, 0, -1):
            previous_date, previous_total = daily_totals[index - 1]
            current_date, current_total = daily_totals[index]
            if current_date == previous_date + timedelta(days=1) and current_total < previous_total:
                current += 1
            else:
                break

        return current, longest, daily_totals[-1][0]

    def _saved_kg(self, daily_totals: list[tuple[date, Decimal]]) -> Decimal:
        if len(daily_totals) < 2:
            return Decimal("0.000")
        midpoint = len(daily_totals) // 2
        baseline_total = sum((total for _, total in daily_totals[:midpoint]), Decimal("0"))
        current_total = sum((total for _, total in daily_totals[midpoint:]), Decimal("0"))
        saved = baseline_total - current_total
        if saved < 0:
            saved = Decimal("0")
        return saved.quantize(Decimal("0.001"))
