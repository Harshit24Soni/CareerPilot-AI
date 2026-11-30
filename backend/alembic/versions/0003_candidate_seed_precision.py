"""Align candidate profile/education nullability & expected graduation precision (ADR-009).

Revision ID: 0003_candidate_seed_precision_alignment
Revises: 0002_candidate_and_resume_schema
Create Date: 2026-12-01 00:26:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_candidate_seed_precision"
down_revision: str | Sequence[str] | None = "0002_candidate_and_resume_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "candidate_profiles",
        "email",
        existing_type=sa.Text(),
        nullable=True,
    )

    op.drop_constraint(
        "ck_candidate_education_active_backlogs",
        "candidate_education",
        type_="check",
    )
    op.alter_column(
        "candidate_education",
        "active_backlogs",
        existing_type=sa.Integer(),
        nullable=True,
        server_default=None,
    )
    op.create_check_constraint(
        "ck_candidate_education_active_backlogs",
        "candidate_education",
        "active_backlogs IS NULL OR active_backlogs >= 0",
    )

    op.add_column(
        "candidate_education",
        sa.Column("expected_graduation_month", sa.Integer(), nullable=True),
    )
    op.add_column(
        "candidate_education",
        sa.Column("expected_graduation_year", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "ck_candidate_education_expected_graduation_month",
        "candidate_education",
        "expected_graduation_month IS NULL OR "
        "(expected_graduation_month >= 1 AND expected_graduation_month <= 12)",
    )
    op.create_check_constraint(
        "ck_candidate_education_expected_graduation_year",
        "candidate_education",
        "expected_graduation_year IS NULL OR "
        "(expected_graduation_year >= 1950 AND expected_graduation_year <= 2100)",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_candidate_education_expected_graduation_year",
        "candidate_education",
        type_="check",
    )
    op.drop_constraint(
        "ck_candidate_education_expected_graduation_month",
        "candidate_education",
        type_="check",
    )
    op.drop_column("candidate_education", "expected_graduation_year")
    op.drop_column("candidate_education", "expected_graduation_month")

    op.drop_constraint(
        "ck_candidate_education_active_backlogs",
        "candidate_education",
        type_="check",
    )
    op.alter_column(
        "candidate_education",
        "active_backlogs",
        existing_type=sa.Integer(),
        nullable=False,
        server_default=sa.text("0"),
    )
    op.create_check_constraint(
        "ck_candidate_education_active_backlogs",
        "candidate_education",
        "active_backlogs >= 0",
    )

    op.alter_column(
        "candidate_profiles",
        "email",
        existing_type=sa.Text(),
        nullable=False,
    )
