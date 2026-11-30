"""Align candidate profile/education nullability & expected graduation precision (ADR-009).

Revision ID: 0003_candidate_seed_precision
Revises: 0002_candidate_and_resume_schema
Create Date: 2026-12-01 00:26:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import context, op

revision: str = "0003_candidate_seed_precision"
down_revision: str | Sequence[str] | None = "0002_candidate_and_resume_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


class NonLosslessDowngradeError(RuntimeError):
    """Raised when downgrading 0003 -> 0002 would fabricate or discard candidate data."""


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


def _verify_lossless_downgrade() -> None:
    """Fail closed before any DDL if rows carry 0003-only NULLs or graduation precision."""
    if context.is_offline_mode():
        return

    bind = op.get_bind()
    null_email_count = int(
        bind.execute(
            sa.text("SELECT count(*) FROM candidate_profiles WHERE email IS NULL")
        ).scalar_one()
    )
    null_backlogs_count = int(
        bind.execute(
            sa.text("SELECT count(*) FROM candidate_education WHERE active_backlogs IS NULL")
        ).scalar_one()
    )
    grad_precision_count = int(
        bind.execute(
            sa.text(
                "SELECT count(*) FROM candidate_education "
                "WHERE expected_graduation_month IS NOT NULL "
                "OR expected_graduation_year IS NOT NULL"
            )
        ).scalar_one()
    )

    blockers: list[str] = []
    if null_email_count > 0:
        blockers.append(
            f"{null_email_count} candidate_profiles row(s) have email IS NULL "
            "(0002 requires NOT NULL; placeholder emails are forbidden)"
        )
    if null_backlogs_count > 0:
        blockers.append(
            f"{null_backlogs_count} candidate_education row(s) have active_backlogs IS NULL "
            "(0002 requires NOT NULL; substituting 0 is forbidden)"
        )
    if grad_precision_count > 0:
        blockers.append(
            f"{grad_precision_count} candidate_education row(s) have "
            "expected_graduation_month/year populated "
            "(dropping columns in 0002 would discard structured graduation precision)"
        )

    if blockers:
        details = "; ".join(blockers)
        raise NonLosslessDowngradeError(
            "Refusing non-lossless downgrade from 0003_candidate_seed_precision to "
            f"0002_candidate_and_resume_schema: {details}. "
            "Export/back up candidate data and remove unmigrated 0003-only values explicitly "
            "outside Alembic before retrying downgrade."
        )


def downgrade() -> None:
    _verify_lossless_downgrade()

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
