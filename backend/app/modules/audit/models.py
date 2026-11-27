"""SQLAlchemy 2.0 models for `audit_logs`, `automation_runs`, and `automation_errors`."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    desc,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import (
    Base,
    CreatedAtMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    utc_now,
)


class AutomationRunType(StrEnum):
    DISCOVERY = "DISCOVERY"
    ELIGIBILITY_MATCHING = "ELIGIBILITY_MATCHING"
    PPO_ANALYSIS = "PPO_ANALYSIS"
    EXPIRATION_CHECK = "EXPIRATION_CHECK"
    NOTIFICATION_DIGEST = "NOTIFICATION_DIGEST"


class AutomationTriggerMode(StrEnum):
    APSCHEDULER = "APSCHEDULER"
    GITHUB_ACTIONS = "GITHUB_ACTIONS"
    MANUAL_API = "MANUAL_API"
    CLI = "CLI"


class AutomationRunStatus(StrEnum):
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ErrorSeverity(StrEnum):
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class AuditLog(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Append-only immutable security and domain audit trail (no `updated_at`)."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_entity", "entity_type", "entity_id"),
        Index("ix_audit_logs_action_created_at", "action", desc("created_at")),
        Index("ix_audit_logs_created_at", desc("created_at")),
    )

    actor: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    request_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    before_state: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    after_state: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )


class AutomationRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tracks background automation runs and prevents overlapping `RUNNING` runs per type."""

    __tablename__ = "automation_runs"
    __table_args__ = (
        CheckConstraint(
            "run_type IN ('DISCOVERY', 'ELIGIBILITY_MATCHING', 'PPO_ANALYSIS', "
            "'EXPIRATION_CHECK', 'NOTIFICATION_DIGEST')",
            name="run_type",
        ),
        CheckConstraint(
            "trigger_mode IN ('APSCHEDULER', 'GITHUB_ACTIONS', 'MANUAL_API', 'CLI')",
            name="trigger_mode",
        ),
        CheckConstraint(
            "status IN ('RUNNING', 'SUCCEEDED', 'PARTIAL_SUCCESS', 'FAILED', 'CANCELLED')",
            name="status",
        ),
        CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at",
            name="ended_after_started",
        ),
        Index(
            "uq_automation_runs_running_type",
            "run_type",
            unique=True,
            postgresql_where=text("status = 'RUNNING'"),
        ),
        Index("ix_automation_runs_type_started", "run_type", desc("started_at")),
    )

    run_type: Mapped[str] = mapped_column(Text, nullable=False)
    trigger_mode: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=AutomationRunStatus.RUNNING.value,
        server_default=text("'RUNNING'"),
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class AutomationError(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Append-only structured module error record (no `updated_at`)."""

    __tablename__ = "automation_errors"
    __table_args__ = (
        CheckConstraint("severity IN ('WARNING', 'ERROR', 'CRITICAL')", name="severity"),
        CheckConstraint("is_resolved = FALSE OR resolved_at IS NOT NULL", name="resolved_at"),
        Index("ix_automation_errors_run_id", "run_id"),
        Index("ix_automation_errors_module_created", "module", desc("created_at")),
        Index(
            "ix_automation_errors_unresolved",
            desc("created_at"),
            postgresql_where=text("is_resolved = FALSE"),
        ),
    )

    run_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("automation_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    module: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=ErrorSeverity.ERROR.value,
        server_default=text("'ERROR'"),
    )
    error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    is_resolved: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
