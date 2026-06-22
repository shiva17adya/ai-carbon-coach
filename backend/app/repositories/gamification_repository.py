from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.activity import CarbonEmissionRecord, DailyActivity
from app.models.gamification import (
    Achievement,
    Badge,
    GreenPointTransaction,
    UserAchievement,
    UserBadge,
    UserStreak,
)
from app.models.user import User


class GamificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_badges(self) -> list[Badge]:
        statement = select(Badge).where(Badge.is_active.is_(True)).order_by(Badge.badge_tier, Badge.name)
        return list(self.db.scalars(statement).all())

    def list_achievements(self) -> list[Achievement]:
        statement = select(Achievement).where(Achievement.is_active.is_(True)).order_by(Achievement.name)
        return list(self.db.scalars(statement).all())

    def get_badge_by_code(self, code: str) -> Badge | None:
        return self.db.scalar(select(Badge).where(Badge.code == code, Badge.is_active.is_(True)))

    def get_achievement_by_code(self, code: str) -> Achievement | None:
        return self.db.scalar(select(Achievement).where(Achievement.code == code, Achievement.is_active.is_(True)))

    def list_user_badges(self, user: User) -> list[UserBadge]:
        statement = (
            select(UserBadge)
            .options(joinedload(UserBadge.badge))
            .where(UserBadge.user_id == user.id)
            .order_by(UserBadge.awarded_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def list_user_achievements(self, user: User) -> list[UserAchievement]:
        statement = (
            select(UserAchievement)
            .options(joinedload(UserAchievement.achievement))
            .where(UserAchievement.user_id == user.id)
            .order_by(UserAchievement.updated_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def list_user_badges_joined(self, user: User) -> list[tuple[UserBadge, Badge]]:
        statement = (
            select(UserBadge, Badge)
            .join(Badge, UserBadge.badge_id == Badge.id)
            .where(UserBadge.user_id == user.id)
            .order_by(UserBadge.awarded_at.desc())
        )
        return list(self.db.execute(statement).all())

    def list_user_achievements_joined(self, user: User) -> list[tuple[UserAchievement, Achievement]]:
        statement = (
            select(UserAchievement, Achievement)
            .join(Achievement, UserAchievement.achievement_id == Achievement.id)
            .where(UserAchievement.user_id == user.id)
            .order_by(Achievement.name)
        )
        return list(self.db.execute(statement).all())

    def list_user_streaks(self, user: User) -> list[UserStreak]:
        statement = select(UserStreak).where(UserStreak.user_id == user.id).order_by(UserStreak.streak_type)
        return list(self.db.scalars(statement).all())

    def total_points(self, user: User) -> int:
        statement = select(func.coalesce(func.sum(GreenPointTransaction.points), 0)).where(
            GreenPointTransaction.user_id == user.id
        )
        return int(self.db.scalar(statement) or 0)

    def list_point_transactions(self, user: User, limit: int, offset: int) -> list[GreenPointTransaction]:
        statement = (
            select(GreenPointTransaction)
            .where(GreenPointTransaction.user_id == user.id)
            .order_by(GreenPointTransaction.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(statement).all())

    def get_user_badge(self, user: User, badge_id: UUID) -> UserBadge | None:
        statement = (
            select(UserBadge)
            .options(joinedload(UserBadge.badge))
            .where(UserBadge.user_id == user.id, UserBadge.badge_id == badge_id)
        )
        return self.db.scalar(statement)

    def award_badge(self, user: User, badge: Badge) -> UserBadge | None:
        existing = self.get_user_badge(user, badge.id)
        if existing is not None:
            return None
        user_badge = UserBadge(user_id=user.id, badge_id=badge.id)
        user_badge.badge = badge
        self.db.add(user_badge)
        self.db.flush()
        self.add_points(
            user=user,
            points=badge.points_reward,
            reason=f"Badge earned: {badge.name}",
            source_type="badge",
            source_id=badge.id,
        )
        return user_badge

    def get_user_achievement(self, user: User, achievement_id: UUID) -> UserAchievement | None:
        statement = (
            select(UserAchievement)
            .options(joinedload(UserAchievement.achievement))
            .where(
                UserAchievement.user_id == user.id,
                UserAchievement.achievement_id == achievement_id,
            )
        )
        return self.db.scalar(statement)

    def upsert_achievement_progress(
        self,
        *,
        user: User,
        achievement: Achievement,
        progress_value: Decimal,
        target_value: Decimal,
        progress_percent: Decimal,
        completed: bool,
    ) -> tuple[UserAchievement, bool]:
        from datetime import UTC, datetime

        user_achievement = self.get_user_achievement(user, achievement.id)
        newly_completed = False
        if user_achievement is None:
            user_achievement = UserAchievement(user_id=user.id, achievement_id=achievement.id)
            user_achievement.achievement = achievement

        was_completed = user_achievement.completed
        user_achievement.progress_value = progress_value
        user_achievement.target_value = target_value
        user_achievement.progress_percent = progress_percent
        user_achievement.completed = completed
        if completed and not was_completed:
            user_achievement.completed_at = datetime.now(UTC)
            newly_completed = True

        self.db.add(user_achievement)
        self.db.flush()
        if newly_completed:
            self.add_points(
                user=user,
                points=achievement.points_reward,
                reason=f"Achievement completed: {achievement.name}",
                source_type="achievement",
                source_id=achievement.id,
            )
        return user_achievement, newly_completed

    def upsert_streak(self, *, user: User, streak_type: str, current: int, longest: int, last_date: date | None) -> UserStreak:
        statement = select(UserStreak).where(UserStreak.user_id == user.id, UserStreak.streak_type == streak_type)
        streak = self.db.scalar(statement)
        if streak is None:
            streak = UserStreak(user_id=user.id, streak_type=streak_type)
        streak.current_count = current
        streak.longest_count = max(longest, streak.longest_count)
        streak.last_activity_date = last_date
        self.db.add(streak)
        self.db.flush()
        return streak

    def add_points(
        self,
        *,
        user: User,
        points: int,
        reason: str,
        source_type: str | None = None,
        source_id: UUID | None = None,
    ) -> GreenPointTransaction:
        transaction = GreenPointTransaction(
            user_id=user.id,
            points=points,
            reason=reason,
            source_type=source_type,
            source_id=source_id,
        )
        self.db.add(transaction)
        self.db.flush()
        return transaction

    def logging_dates(self, user: User) -> list[date]:
        statement = (
            select(DailyActivity.activity_date)
            .where(DailyActivity.user_id == user.id)
            .group_by(DailyActivity.activity_date)
            .order_by(DailyActivity.activity_date)
        )
        return [row[0] for row in self.db.execute(statement).all()]

    def daily_emission_totals(self, user: User) -> list[tuple[date, Decimal]]:
        statement = (
            select(CarbonEmissionRecord.activity_date, func.coalesce(func.sum(CarbonEmissionRecord.co2e_kg), 0))
            .where(CarbonEmissionRecord.user_id == user.id)
            .group_by(CarbonEmissionRecord.activity_date)
            .order_by(CarbonEmissionRecord.activity_date)
        )
        return [(row[0], Decimal(row[1])) for row in self.db.execute(statement).all()]

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, obj) -> None:
        self.db.refresh(obj)
