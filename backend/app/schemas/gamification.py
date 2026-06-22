from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BadgeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    description: str
    icon_name: str | None
    badge_tier: str
    criteria: dict
    points_reward: int


class UserBadgeRead(BaseModel):
    id: UUID
    badge: BadgeRead
    awarded_at: datetime


class AchievementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    description: str
    criteria: dict
    points_reward: int


class UserAchievementRead(BaseModel):
    id: UUID
    achievement: AchievementRead
    progress_value: Decimal
    target_value: Decimal | None
    progress_percent: Decimal
    completed: bool
    completed_at: datetime | None
    updated_at: datetime


class GreenPointTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    points: int
    reason: str
    source_type: str | None
    source_id: UUID | None
    created_at: datetime


class UserStreakRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    streak_type: str
    current_count: int
    longest_count: int
    last_activity_date: date | None
    updated_at: datetime


class GamificationSummaryRead(BaseModel):
    total_points: int
    badges: list[UserBadgeRead]
    achievements: list[UserAchievementRead]
    streaks: list[UserStreakRead]


class GamificationEvaluationRead(BaseModel):
    summary: GamificationSummaryRead
    newly_awarded_badges: list[UserBadgeRead]
    newly_completed_achievements: list[UserAchievementRead]
    points_awarded: int
