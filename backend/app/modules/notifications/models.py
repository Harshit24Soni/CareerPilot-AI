"""SQLAlchemy 2.0 model for `notifications`."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Text, desc, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NotificationCategory(StrEnum):
    EXCELLENT_MATCH = "EXCELLENT_MATCH"
    CONFIRMED_PPO = "CONFIRMED_PPO"
    DEADLINE_REMINDER = "DEADLINE_REMINDER"
    APPROVAL_REMINDER = "APPROVAL_REMINDER"
    SOURCE_FAILURE = "SOURCE_FAILURE"
    INTERVIEW_REMINDER = "INTERVIEW_REMINDER"
    SYSTEM = "SYSTEM"


class NotificationSeverity(StrEnum):
    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class Notification(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Dashboard and opt-in email notification record."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "category IN ('EXCELLENT_MATCH', 'CONFIRMED_PPO', 'DEADLINE_REMINDER', "
            "'APPROVAL_REMINDER', 'SOURCE_FAILURE', 'INTERVIEW_REMINDER', 'SYSTEM')",
            name="category",
        ),
        CheckConstraint(
            "severity IN ('INFO', 'SUCCESS', 'WARNING', 'CRITICAL')",
            name="severity",
        ),
        CheckConstraint("is_read = FALSE OR read_at IS NOT NULL", name="read_at"),
        Index("ix_notifications_unread_created", "is_read", desc("created_at")),
        Index("ix_notifications_category_created", "category", desc("created_at")),
    )

    category: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=NotificationSeverity.INFO.value,
        server_default=text("'INFO'"),
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    action_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    email_sent: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    email_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
