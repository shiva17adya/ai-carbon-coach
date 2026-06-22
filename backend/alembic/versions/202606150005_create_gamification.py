"""create gamification

Revision ID: 202606150005
Revises: 202606150004
Create Date: 2026-06-15 00:05:00
"""
from typing import Sequence, Union
from uuid import UUID

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202606150005"
down_revision: Union[str, None] = "202606150004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


BADGES = [
    {
        "id": UUID("10000000-0000-4000-8000-000000000001"),
        "code": "seven_day_logger",
        "name": "7-Day Logger",
        "description": "Logged at least one activity for seven consecutive days.",
        "icon_name": "calendar-check",
        "badge_tier": "bronze",
        "criteria": {"streak_type": "logging", "target_days": 7},
        "points_reward": 70,
        "is_active": True,
    },
    {
        "id": UUID("10000000-0000-4000-8000-000000000002"),
        "code": "thirty_day_reducer",
        "name": "30-Day Reducer",
        "description": "Maintained a thirty-day reduction streak.",
        "icon_name": "trending-down",
        "badge_tier": "gold",
        "criteria": {"streak_type": "reduction", "target_days": 30},
        "points_reward": 300,
        "is_active": True,
    },
    {
        "id": UUID("10000000-0000-4000-8000-000000000003"),
        "code": "hundred_kg_saved",
        "name": "100 kg CO2 Saved",
        "description": "Saved at least 100 kg CO2e compared with the previous comparable period.",
        "icon_name": "leaf",
        "badge_tier": "silver",
        "criteria": {"saved_kg": 100},
        "points_reward": 500,
        "is_active": True,
    },
]

ACHIEVEMENTS = [
    {
        "id": UUID("20000000-0000-4000-8000-000000000001"),
        "code": "logging_streak_7",
        "name": "7-Day Logging Streak",
        "description": "Log activities for seven consecutive days.",
        "criteria": {"metric": "logging_streak_days", "target": 7},
        "points_reward": 70,
        "is_active": True,
    },
    {
        "id": UUID("20000000-0000-4000-8000-000000000002"),
        "code": "reduction_streak_30",
        "name": "30-Day Reduction Streak",
        "description": "Keep daily emissions lower than the previous logged day for thirty consecutive comparisons.",
        "criteria": {"metric": "reduction_streak_days", "target": 30},
        "points_reward": 300,
        "is_active": True,
    },
    {
        "id": UUID("20000000-0000-4000-8000-000000000003"),
        "code": "co2_saved_100kg",
        "name": "100 kg CO2 Saved",
        "description": "Save 100 kg CO2e compared with the previous comparable period.",
        "criteria": {"metric": "co2_saved_kg", "target": 100},
        "points_reward": 500,
        "is_active": True,
    },
]


def upgrade() -> None:
    op.create_table(
        "badges",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("icon_name", sa.String(length=80), nullable=True),
        sa.Column("badge_tier", sa.String(length=30), nullable=False, server_default="bronze"),
        sa.Column("criteria", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("points_reward", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_badges_code", "badges", ["code"], unique=True)

    op.create_table(
        "achievements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("criteria", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("points_reward", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_achievements_code", "achievements", ["code"], unique=True)

    op.create_table(
        "user_badges",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("badge_id", sa.Uuid(), nullable=False),
        sa.Column("awarded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["badge_id"], ["badges.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "badge_id", name="uq_user_badges_user_badge"),
    )
    op.create_index("ix_user_badges_user_id", "user_badges", ["user_id"], unique=False)

    op.create_table(
        "user_achievements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("achievement_id", sa.Uuid(), nullable=False),
        sa.Column("progress_value", sa.Numeric(12, 3), nullable=False, server_default="0"),
        sa.Column("target_value", sa.Numeric(12, 3), nullable=True),
        sa.Column("progress_percent", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["achievement_id"], ["achievements.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievements_user_achievement"),
    )
    op.create_index("ix_user_achievements_user_id", "user_achievements", ["user_id"], unique=False)

    op.create_table(
        "green_point_transactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=160), nullable=False),
        sa.Column("source_type", sa.String(length=60), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_green_point_transactions_user_id", "green_point_transactions", ["user_id"], unique=False)
    op.create_index(
        "ix_green_point_transactions_user_created",
        "green_point_transactions",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )

    op.create_table(
        "user_streaks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("streak_type", sa.String(length=50), nullable=False),
        sa.Column("current_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("longest_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_activity_date", sa.Date(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "streak_type", name="uq_user_streaks_user_type"),
    )
    op.create_index("ix_user_streaks_user_id", "user_streaks", ["user_id"], unique=False)

    badges = sa.table(
        "badges",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("icon_name", sa.String()),
        sa.column("badge_tier", sa.String()),
        sa.column("criteria", postgresql.JSONB()),
        sa.column("points_reward", sa.Integer()),
        sa.column("is_active", sa.Boolean()),
    )
    achievements = sa.table(
        "achievements",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("criteria", postgresql.JSONB()),
        sa.column("points_reward", sa.Integer()),
        sa.column("is_active", sa.Boolean()),
    )
    op.bulk_insert(badges, BADGES)
    op.bulk_insert(achievements, ACHIEVEMENTS)


def downgrade() -> None:
    op.drop_index("ix_user_streaks_user_id", table_name="user_streaks")
    op.drop_table("user_streaks")
    op.drop_index("ix_green_point_transactions_user_created", table_name="green_point_transactions")
    op.drop_index("ix_green_point_transactions_user_id", table_name="green_point_transactions")
    op.drop_table("green_point_transactions")
    op.drop_index("ix_user_achievements_user_id", table_name="user_achievements")
    op.drop_table("user_achievements")
    op.drop_index("ix_user_badges_user_id", table_name="user_badges")
    op.drop_table("user_badges")
    op.drop_index("ix_achievements_code", table_name="achievements")
    op.drop_table("achievements")
    op.drop_index("ix_badges_code", table_name="badges")
    op.drop_table("badges")
