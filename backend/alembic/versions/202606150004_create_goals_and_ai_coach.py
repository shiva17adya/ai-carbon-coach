"""create goals and ai coach

Revision ID: 202606150004
Revises: 202606150003
Create Date: 2026-06-15 00:04:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202606150004"
down_revision: Union[str, None] = "202606150003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "goals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("goal_type", sa.String(length=50), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=True),
        sa.Column("baseline_start_date", sa.Date(), nullable=False),
        sa.Column("baseline_end_date", sa.Date(), nullable=False),
        sa.Column("target_start_date", sa.Date(), nullable=False),
        sa.Column("target_end_date", sa.Date(), nullable=False),
        sa.Column("target_reduction_kg", sa.Numeric(12, 3), nullable=True),
        sa.Column("target_reduction_percent", sa.Numeric(5, 2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_goals_user_id", "goals", ["user_id"], unique=False)
    op.create_index("ix_goals_user_status", "goals", ["user_id", "status"], unique=False)

    op.create_table(
        "ai_recommendations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("recommendation_type", sa.String(length=60), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False),
        sa.Column("estimated_monthly_saving_kg", sa.Numeric(12, 3), nullable=True),
        sa.Column("action_steps", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("model_used", sa.String(length=80), nullable=True),
        sa.Column("prompt_version", sa.String(length=40), nullable=False, server_default="ai-coach-v1"),
        sa.Column("input_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("accepted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("dismissed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_recommendations_user_id", "ai_recommendations", ["user_id"], unique=False)
    op.create_index(
        "ix_ai_recommendations_user_created",
        "ai_recommendations",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )

    op.create_table(
        "weekly_sustainability_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("week_start_date", sa.Date(), nullable=False),
        sa.Column("week_end_date", sa.Date(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("wins", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("concerns", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("next_week_focus", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("total_co2e_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("model_used", sa.String(length=80), nullable=True),
        sa.Column("prompt_version", sa.String(length=40), nullable=False, server_default="ai-coach-v1"),
        sa.Column("input_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_weekly_reports_user_week",
        "weekly_sustainability_reports",
        ["user_id", "week_start_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_weekly_reports_user_week", table_name="weekly_sustainability_reports")
    op.drop_table("weekly_sustainability_reports")
    op.drop_index("ix_ai_recommendations_user_created", table_name="ai_recommendations")
    op.drop_index("ix_ai_recommendations_user_id", table_name="ai_recommendations")
    op.drop_table("ai_recommendations")
    op.drop_index("ix_goals_user_status", table_name="goals")
    op.drop_index("ix_goals_user_id", table_name="goals")
    op.drop_table("goals")
