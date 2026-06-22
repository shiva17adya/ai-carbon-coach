"""create user profiles

Revision ID: 202606150002
Revises: 202606150001
Create Date: 2026-06-15 00:02:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "202606150002"
down_revision: Union[str, None] = "202606150001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("country", sa.String(length=80), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("household_size", sa.Integer(), nullable=True),
        sa.Column("diet_type", sa.String(length=40), nullable=True),
        sa.Column("primary_transport", sa.String(length=40), nullable=True),
        sa.Column("preferred_units", sa.String(length=20), nullable=False, server_default="metric"),
        sa.Column("monthly_electricity_baseline", sa.Numeric(10, 2), nullable=True),
        sa.Column("sustainability_goal", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_profiles_user_id", "user_profiles", ["user_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_user_profiles_user_id", table_name="user_profiles")
    op.drop_table("user_profiles")
