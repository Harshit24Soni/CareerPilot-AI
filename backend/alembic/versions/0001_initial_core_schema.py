"""Initial Phase 0 core schema: settings, audit logs, automation runs/errors, notifications.

Revision ID: 0001_initial_core_schema
Revises:
Create Date: 2026-11-27 23:25:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial_core_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "system_settings",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column(
            "value",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "is_sensitive",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_system_settings"),
        sa.UniqueConstraint("key", name="uq_system_settings_key"),
    )

    op.create_table(
        "audit_logs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("entity_type", sa.Text(), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("request_id", sa.Text(), nullable=True),
        sa.Column("before_state", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("after_state", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_audit_logs"),
    )
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])
    op.create_index(
        "ix_audit_logs_action_created_at",
        "audit_logs",
        ["action", sa.desc("created_at")],
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", [sa.desc("created_at")])

    op.create_table(
        "automation_runs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("run_type", sa.Text(), nullable=False),
        sa.Column("trigger_mode", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Text(),
            server_default=sa.text("'RUNNING'"),
            nullable=False,
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "summary",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "run_type IN ('DISCOVERY', 'ELIGIBILITY_MATCHING', 'PPO_ANALYSIS', "
            "'EXPIRATION_CHECK', 'NOTIFICATION_DIGEST')",
            name="ck_automation_runs_run_type",
        ),
        sa.CheckConstraint(
            "trigger_mode IN ('APSCHEDULER', 'GITHUB_ACTIONS', 'MANUAL_API', 'CLI')",
            name="ck_automation_runs_trigger_mode",
        ),
        sa.CheckConstraint(
            "status IN ('RUNNING', 'SUCCEEDED', 'PARTIAL_SUCCESS', 'FAILED', 'CANCELLED')",
            name="ck_automation_runs_status",
        ),
        sa.CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at",
            name="ck_automation_runs_ended_after_started",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_automation_runs"),
    )
    op.create_index(
        "uq_automation_runs_running_type",
        "automation_runs",
        ["run_type"],
        unique=True,
        postgresql_where=sa.text("status = 'RUNNING'"),
    )
    op.create_index(
        "ix_automation_runs_type_started",
        "automation_runs",
        ["run_type", sa.desc("started_at")],
    )

    op.create_table(
        "automation_errors",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("module", sa.Text(), nullable=False),
        sa.Column(
            "severity",
            sa.Text(),
            server_default=sa.text("'ERROR'"),
            nullable=False,
        ),
        sa.Column("error_code", sa.Text(), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column(
            "context",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "is_resolved",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "severity IN ('WARNING', 'ERROR', 'CRITICAL')",
            name="ck_automation_errors_severity",
        ),
        sa.CheckConstraint(
            "is_resolved = FALSE OR resolved_at IS NOT NULL",
            name="ck_automation_errors_resolved_at",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["automation_runs.id"],
            name="fk_automation_errors_run_id",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_automation_errors"),
    )
    op.create_index("ix_automation_errors_run_id", "automation_errors", ["run_id"])
    op.create_index(
        "ix_automation_errors_module_created",
        "automation_errors",
        ["module", sa.desc("created_at")],
    )
    op.create_index(
        "ix_automation_errors_unresolved",
        "automation_errors",
        [sa.desc("created_at")],
        postgresql_where=sa.text("is_resolved = FALSE"),
    )

    op.create_table(
        "notifications",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column(
            "severity",
            sa.Text(),
            server_default=sa.text("'INFO'"),
            nullable=False,
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("entity_type", sa.Text(), nullable=True),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action_url", sa.Text(), nullable=True),
        sa.Column(
            "is_read",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "email_sent",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("email_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('EXCELLENT_MATCH', 'CONFIRMED_PPO', 'DEADLINE_REMINDER', "
            "'APPROVAL_REMINDER', 'SOURCE_FAILURE', 'INTERVIEW_REMINDER', 'SYSTEM')",
            name="ck_notifications_category",
        ),
        sa.CheckConstraint(
            "severity IN ('INFO', 'SUCCESS', 'WARNING', 'CRITICAL')",
            name="ck_notifications_severity",
        ),
        sa.CheckConstraint(
            "is_read = FALSE OR read_at IS NOT NULL",
            name="ck_notifications_read_at",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notifications"),
    )
    op.create_index(
        "ix_notifications_unread_created",
        "notifications",
        ["is_read", sa.desc("created_at")],
    )
    op.create_index(
        "ix_notifications_category_created",
        "notifications",
        ["category", sa.desc("created_at")],
    )


def downgrade() -> None:
    op.drop_index("ix_notifications_category_created", table_name="notifications")
    op.drop_index("ix_notifications_unread_created", table_name="notifications")
    op.drop_table("notifications")

    op.drop_index("ix_automation_errors_unresolved", table_name="automation_errors")
    op.drop_index("ix_automation_errors_module_created", table_name="automation_errors")
    op.drop_index("ix_automation_errors_run_id", table_name="automation_errors")
    op.drop_table("automation_errors")

    op.drop_index("ix_automation_runs_type_started", table_name="automation_runs")
    op.drop_index("uq_automation_runs_running_type", table_name="automation_runs")
    op.drop_table("automation_runs")

    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_entity", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_table("system_settings")
