"""create ml predictions

Revision ID: 202606150006
Revises: 202606150005
Create Date: 2026-06-15 00:06:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202606150006"
down_revision: Union[str, None] = "202606150005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "footprint_prediction_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("model_name", sa.String(length=80), nullable=False),
        sa.Column("model_version", sa.String(length=40), nullable=False, server_default="v1"),
        sa.Column("training_start_date", sa.Date(), nullable=True),
        sa.Column("training_end_date", sa.Date(), nullable=True),
        sa.Column("prediction_start_date", sa.Date(), nullable=False),
        sa.Column("prediction_end_date", sa.Date(), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("training_days", sa.Integer(), nullable=False),
        sa.Column("mae_kg", sa.Numeric(12, 3), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_footprint_prediction_runs_user_id", "footprint_prediction_runs", ["user_id"], unique=False)
    op.create_index(
        "ix_footprint_prediction_runs_user_created",
        "footprint_prediction_runs",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )

    op.create_table(
        "footprint_predictions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("prediction_date", sa.Date(), nullable=False),
        sa.Column("predicted_total_co2e_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("lower_bound_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("upper_bound_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["footprint_prediction_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_footprint_predictions_run_id", "footprint_predictions", ["run_id"], unique=False)
    op.create_index("ix_footprint_predictions_user_id", "footprint_predictions", ["user_id"], unique=False)
    op.create_index(
        "ix_footprint_predictions_user_date",
        "footprint_predictions",
        ["user_id", "prediction_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_footprint_predictions_user_date", table_name="footprint_predictions")
    op.drop_index("ix_footprint_predictions_user_id", table_name="footprint_predictions")
    op.drop_index("ix_footprint_predictions_run_id", table_name="footprint_predictions")
    op.drop_table("footprint_predictions")
    op.drop_index("ix_footprint_prediction_runs_user_created", table_name="footprint_prediction_runs")
    op.drop_index("ix_footprint_prediction_runs_user_id", table_name="footprint_prediction_runs")
    op.drop_table("footprint_prediction_runs")
