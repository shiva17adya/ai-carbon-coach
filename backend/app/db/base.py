from app.db.session import Base
from app.models.ai import AIRecommendation, WeeklySustainabilityReport
from app.models.activity import (
    ActivityCategory,
    ActivityType,
    CarbonEmissionRecord,
    DailyActivity,
    EmissionFactor,
)
from app.models.goal import Goal
from app.models.gamification import (
    Achievement,
    Badge,
    GreenPointTransaction,
    UserAchievement,
    UserBadge,
    UserStreak,
)
from app.models.ml import FootprintPrediction, FootprintPredictionRun
from app.models.user import User, UserProfile

__all__ = [
    "ActivityCategory",
    "ActivityType",
    "AIRecommendation",
    "Achievement",
    "Badge",
    "Base",
    "CarbonEmissionRecord",
    "DailyActivity",
    "EmissionFactor",
    "FootprintPrediction",
    "FootprintPredictionRun",
    "Goal",
    "GreenPointTransaction",
    "User",
    "UserAchievement",
    "UserBadge",
    "UserProfile",
    "UserStreak",
    "WeeklySustainabilityReport",
]
