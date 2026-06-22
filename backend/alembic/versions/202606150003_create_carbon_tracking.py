"""create carbon tracking

Revision ID: 202606150003
Revises: 202606150002
Create Date: 2026-06-15 00:03:00
"""
from datetime import date
from decimal import Decimal
from typing import Sequence, Union
from uuid import UUID

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202606150003"
down_revision: Union[str, None] = "202606150002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TRANSPORTATION_ID = UUID("11111111-1111-4111-8111-111111111111")
FOOD_ID = UUID("22222222-2222-4222-8222-222222222222")
ENERGY_ID = UUID("33333333-3333-4333-8333-333333333333")

ACTIVITY_TYPES = {
    "car": UUID("aaaaaaaa-0001-4000-8000-000000000001"),
    "bike": UUID("aaaaaaaa-0002-4000-8000-000000000002"),
    "bus": UUID("aaaaaaaa-0003-4000-8000-000000000003"),
    "metro": UUID("aaaaaaaa-0004-4000-8000-000000000004"),
    "flight": UUID("aaaaaaaa-0005-4000-8000-000000000005"),
    "vegetarian": UUID("bbbbbbbb-0001-4000-8000-000000000001"),
    "non_vegetarian": UUID("bbbbbbbb-0002-4000-8000-000000000002"),
    "dairy": UUID("bbbbbbbb-0003-4000-8000-000000000003"),
    "electricity": UUID("cccccccc-0001-4000-8000-000000000001"),
    "ac_usage": UUID("cccccccc-0002-4000-8000-000000000002"),
}


def upgrade() -> None:
    op.create_table(
        "activity_categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_activity_categories_code", "activity_categories", ["code"], unique=True)

    op.create_table(
        "activity_types",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("default_unit", sa.String(length=30), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.ForeignKeyConstraint(["category_id"], ["activity_categories.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_activity_types_code", "activity_types", ["code"], unique=True)

    op.create_table(
        "emission_factors",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("activity_type_id", sa.Uuid(), nullable=False),
        sa.Column("unit", sa.String(length=30), nullable=False),
        sa.Column("factor_kg_co2e", sa.Numeric(12, 6), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("region", sa.String(length=80), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["activity_type_id"], ["activity_types.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_emission_factors_lookup",
        "emission_factors",
        ["activity_type_id", "unit", "region", "is_active"],
        unique=False,
    )

    op.create_table(
        "daily_activities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("activity_type_id", sa.Uuid(), nullable=False),
        sa.Column("activity_date", sa.Date(), nullable=False),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit", sa.String(length=30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["activity_type_id"], ["activity_types.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_daily_activities_user_id", "daily_activities", ["user_id"], unique=False)
    op.create_index("ix_daily_activities_activity_date", "daily_activities", ["activity_date"], unique=False)
    op.create_index(
        "ix_daily_activities_user_date",
        "daily_activities",
        ["user_id", sa.text("activity_date DESC")],
        unique=False,
    )

    op.create_table(
        "carbon_emission_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("daily_activity_id", sa.Uuid(), nullable=False),
        sa.Column("emission_factor_id", sa.Uuid(), nullable=False),
        sa.Column("activity_date", sa.Date(), nullable=False),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit", sa.String(length=30), nullable=False),
        sa.Column("factor_kg_co2e", sa.Numeric(12, 6), nullable=False),
        sa.Column("co2e_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("calculation_version", sa.String(length=40), nullable=False, server_default="v1"),
        sa.Column("calculated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["daily_activity_id"], ["daily_activities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["emission_factor_id"], ["emission_factors.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("daily_activity_id", name="uq_emission_records_daily_activity_id"),
    )
    op.create_index("ix_carbon_emission_records_user_id", "carbon_emission_records", ["user_id"], unique=False)
    op.create_index(
        "ix_carbon_emission_records_activity_date",
        "carbon_emission_records",
        ["activity_date"],
        unique=False,
    )
    op.create_index(
        "ix_carbon_emission_records_user_date",
        "carbon_emission_records",
        ["user_id", sa.text("activity_date DESC")],
        unique=False,
    )

    activity_categories = sa.table(
        "activity_categories",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("description", sa.Text()),
    )
    op.bulk_insert(
        activity_categories,
        [
            {
                "id": TRANSPORTATION_ID,
                "code": "transportation",
                "name": "Transportation",
                "description": "Travel and commute activities",
            },
            {"id": FOOD_ID, "code": "food", "name": "Food", "description": "Meal and diet activities"},
            {"id": ENERGY_ID, "code": "energy", "name": "Energy", "description": "Home energy usage"},
        ],
    )

    activity_types = sa.table(
        "activity_types",
        sa.column("id", sa.Uuid()),
        sa.column("category_id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("default_unit", sa.String()),
        sa.column("is_active", sa.Boolean()),
    )
    op.bulk_insert(
        activity_types,
        [
            {"id": ACTIVITY_TYPES["car"], "category_id": TRANSPORTATION_ID, "code": "car", "name": "Car", "default_unit": "km", "is_active": True},
            {"id": ACTIVITY_TYPES["bike"], "category_id": TRANSPORTATION_ID, "code": "bike", "name": "Bike", "default_unit": "km", "is_active": True},
            {"id": ACTIVITY_TYPES["bus"], "category_id": TRANSPORTATION_ID, "code": "bus", "name": "Bus", "default_unit": "km", "is_active": True},
            {"id": ACTIVITY_TYPES["metro"], "category_id": TRANSPORTATION_ID, "code": "metro", "name": "Metro", "default_unit": "km", "is_active": True},
            {"id": ACTIVITY_TYPES["flight"], "category_id": TRANSPORTATION_ID, "code": "flight", "name": "Flight", "default_unit": "km", "is_active": True},
            {"id": ACTIVITY_TYPES["vegetarian"], "category_id": FOOD_ID, "code": "vegetarian", "name": "Vegetarian Meal", "default_unit": "meal", "is_active": True},
            {"id": ACTIVITY_TYPES["non_vegetarian"], "category_id": FOOD_ID, "code": "non_vegetarian", "name": "Non Vegetarian Meal", "default_unit": "meal", "is_active": True},
            {"id": ACTIVITY_TYPES["dairy"], "category_id": FOOD_ID, "code": "dairy", "name": "Dairy Serving", "default_unit": "serving", "is_active": True},
            {"id": ACTIVITY_TYPES["electricity"], "category_id": ENERGY_ID, "code": "electricity", "name": "Electricity", "default_unit": "kwh", "is_active": True},
            {"id": ACTIVITY_TYPES["ac_usage"], "category_id": ENERGY_ID, "code": "ac_usage", "name": "AC Usage", "default_unit": "hour", "is_active": True},
        ],
    )

    emission_factors = sa.table(
        "emission_factors",
        sa.column("id", sa.Uuid()),
        sa.column("activity_type_id", sa.Uuid()),
        sa.column("unit", sa.String()),
        sa.column("factor_kg_co2e", sa.Numeric()),
        sa.column("source", sa.String()),
        sa.column("region", sa.String()),
        sa.column("valid_from", sa.Date()),
        sa.column("is_active", sa.Boolean()),
    )
    op.bulk_insert(
        emission_factors,
        [
            {"id": UUID("dddddddd-0001-4000-8000-000000000001"), "activity_type_id": ACTIVITY_TYPES["car"], "unit": "km", "factor_kg_co2e": Decimal("0.192000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("dddddddd-0002-4000-8000-000000000002"), "activity_type_id": ACTIVITY_TYPES["bike"], "unit": "km", "factor_kg_co2e": Decimal("0.103000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("dddddddd-0003-4000-8000-000000000003"), "activity_type_id": ACTIVITY_TYPES["bus"], "unit": "km", "factor_kg_co2e": Decimal("0.089000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("dddddddd-0004-4000-8000-000000000004"), "activity_type_id": ACTIVITY_TYPES["metro"], "unit": "km", "factor_kg_co2e": Decimal("0.041000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("dddddddd-0005-4000-8000-000000000005"), "activity_type_id": ACTIVITY_TYPES["flight"], "unit": "km", "factor_kg_co2e": Decimal("0.255000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("eeeeeeee-0001-4000-8000-000000000001"), "activity_type_id": ACTIVITY_TYPES["vegetarian"], "unit": "meal", "factor_kg_co2e": Decimal("1.700000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("eeeeeeee-0002-4000-8000-000000000002"), "activity_type_id": ACTIVITY_TYPES["non_vegetarian"], "unit": "meal", "factor_kg_co2e": Decimal("5.000000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("eeeeeeee-0003-4000-8000-000000000003"), "activity_type_id": ACTIVITY_TYPES["dairy"], "unit": "serving", "factor_kg_co2e": Decimal("1.200000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("ffffffff-0001-4000-8000-000000000001"), "activity_type_id": ACTIVITY_TYPES["electricity"], "unit": "kwh", "factor_kg_co2e": Decimal("0.820000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
            {"id": UUID("ffffffff-0002-4000-8000-000000000002"), "activity_type_id": ACTIVITY_TYPES["ac_usage"], "unit": "hour", "factor_kg_co2e": Decimal("1.500000"), "source": "Initial platform default", "region": "global", "valid_from": date(2026, 1, 1), "is_active": True},
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_carbon_emission_records_user_date", table_name="carbon_emission_records")
    op.drop_index("ix_carbon_emission_records_activity_date", table_name="carbon_emission_records")
    op.drop_index("ix_carbon_emission_records_user_id", table_name="carbon_emission_records")
    op.drop_table("carbon_emission_records")
    op.drop_index("ix_daily_activities_user_date", table_name="daily_activities")
    op.drop_index("ix_daily_activities_activity_date", table_name="daily_activities")
    op.drop_index("ix_daily_activities_user_id", table_name="daily_activities")
    op.drop_table("daily_activities")
    op.drop_index("ix_emission_factors_lookup", table_name="emission_factors")
    op.drop_table("emission_factors")
    op.drop_index("ix_activity_types_code", table_name="activity_types")
    op.drop_table("activity_types")
    op.drop_index("ix_activity_categories_code", table_name="activity_categories")
    op.drop_table("activity_categories")
