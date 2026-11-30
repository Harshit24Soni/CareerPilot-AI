"""SQLAlchemy 2.0 ORM models for the 6 Resume domain tables (Phase 1)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    desc,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models_base import (
    Base,
    CreatedAtMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class ResumeMimeType(StrEnum):
    PDF = "application/pdf"
    DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class ResumeParseStatus(StrEnum):
    PENDING = "PENDING"
    PARSING = "PARSING"
    PARSED = "PARSED"
    FAILED = "FAILED"


class ResumeSectionType(StrEnum):
    SUMMARY = "SUMMARY"
    EDUCATION = "EDUCATION"
    EXPERIENCE = "EXPERIENCE"
    PROJECTS = "PROJECTS"
    SKILLS = "SKILLS"
    CERTIFICATIONS = "CERTIFICATIONS"
    ACHIEVEMENTS = "ACHIEVEMENTS"
    OTHER = "OTHER"


class AnalyzerGenerationMode(StrEnum):
    DETERMINISTIC = "DETERMINISTIC"
    OLLAMA = "OLLAMA"
    GEMINI = "GEMINI"
    HYBRID = "HYBRID"


class GeneratedDocType(StrEnum):
    RESUME_DOCX = "RESUME_DOCX"
    RESUME_PDF = "RESUME_PDF"
    COVER_LETTER_DOCX = "COVER_LETTER_DOCX"
    COVER_LETTER_PDF = "COVER_LETTER_PDF"


MAX_RESUME_FILE_SIZE_BYTES = 10_485_760  # 10 MiB hard upload limit (ADR-008)

_MIME_CHECK_SQL = (
    "mime_type IN ('application/pdf', "
    "'application/vnd.openxmlformats-officedocument.wordprocessingml.document')"
)
_MODE_CHECK_SQL_TEMPLATE = "{col} IN ('DETERMINISTIC', 'OLLAMA', 'GEMINI', 'HYBRID')"


class Resume(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Uploaded candidate resume with private storage key, master guard, and retention state."""

    __tablename__ = "resumes"
    __table_args__ = (
        CheckConstraint(
            f"file_size_bytes > 0 AND file_size_bytes <= {MAX_RESUME_FILE_SIZE_BYTES}",
            name="file_size",
        ),
        CheckConstraint(_MIME_CHECK_SQL, name="mime_type"),
        CheckConstraint(
            "parse_status IN ('PENDING', 'PARSING', 'PARSED', 'FAILED')",
            name="parse_status",
        ),
        Index(
            "uq_resumes_single_active_master",
            "candidate_id",
            unique=True,
            postgresql_where=text(
                "is_master = TRUE AND archived_at IS NULL AND deleted_at IS NULL"
            ),
        ),
        Index("ix_resumes_candidate_created", "candidate_id", desc("created_at")),
        Index(
            "ix_resumes_candidate_hash",
            "candidate_id",
            "file_hash",
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    version_label: Mapped[str] = mapped_column(Text, nullable=False)
    original_filename: Mapped[str] = mapped_column(Text, nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_hash: Mapped[str] = mapped_column(Text, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(Text, nullable=False)
    is_master: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    parse_status: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=ResumeParseStatus.PENDING.value,
        server_default=text("'PENDING'"),
    )
    parsed_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    file_purged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    sections: Mapped[list[ResumeSection]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    skills: Mapped[list[ResumeSkill]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    analyses: Mapped[list[ResumeAnalysis]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    job_mappings: Mapped[list[ResumeJobMapping]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ResumeSection(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Parsed structural sections extracted from an uploaded resume."""

    __tablename__ = "resume_sections"
    __table_args__ = (
        CheckConstraint(
            "section_type IN ('SUMMARY', 'EDUCATION', 'EXPERIENCE', 'PROJECTS', "
            "'SKILLS', 'CERTIFICATIONS', 'ACHIEVEMENTS', 'OTHER')",
            name="section_type",
        ),
        Index("ix_resume_sections_resume_order", "resume_id", "display_order"),
    )

    resume_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
    )
    section_type: Mapped[str] = mapped_column(Text, nullable=False)
    heading: Mapped[str] = mapped_column(Text, nullable=False)
    display_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    structured_content: Mapped[dict[str, Any] | list[Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    resume: Mapped[Resume] = relationship(back_populates="sections")


class ResumeSkill(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Append-only parsed skill tokens associated with a resume."""

    __tablename__ = "resume_skills"
    __table_args__ = (
        UniqueConstraint(
            "resume_id",
            "normalized_name",
            name="uq_resume_skills_resume_norm",
        ),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence"),
    )

    resume_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill_name: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_name: Mapped[str] = mapped_column(Text, nullable=False)
    section_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[Decimal] = mapped_column(
        Numeric(4, 3),
        nullable=False,
        default=Decimal("1.000"),
        server_default=text("1.000"),
    )

    resume: Mapped[Resume] = relationship(back_populates="skills")


class ResumeAnalysis(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Append-only ATS keyword and gap analysis snapshot (`job_id` FK added in `0003`)."""

    __tablename__ = "resume_analyses"
    __table_args__ = (
        CheckConstraint(
            "ats_score IS NULL OR (ats_score >= 0 AND ats_score <= 100)",
            name="ats_score",
        ),
        CheckConstraint(
            _MODE_CHECK_SQL_TEMPLATE.format(col="analyzer_mode"),
            name="analyzer_mode",
        ),
        Index(
            "ix_resume_analyses_resume_job",
            "resume_id",
            "job_id",
            desc("created_at"),
        ),
        Index("ix_resume_analyses_job_id", "job_id"),
    )

    resume_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    target_role: Mapped[str | None] = mapped_column(Text, nullable=True)
    ats_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    ats_keywords: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    matched_keywords: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    missing_keywords: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    recommendations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    missing_profile_fields: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    analyzer_mode: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=AnalyzerGenerationMode.DETERMINISTIC.value,
        server_default=text("'DETERMINISTIC'"),
    )

    resume: Mapped[Resume] = relationship(back_populates="analyses")


class ResumeJobMapping(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Maps verified candidate facts to highlight for a target job (`job_id` FK added in `0003`)."""

    __tablename__ = "resume_job_mappings"
    __table_args__ = (
        UniqueConstraint("resume_id", "job_id", name="uq_resume_job_mappings_resume_job"),
        CheckConstraint(
            "relevance_score IS NULL OR (relevance_score >= 0 AND relevance_score <= 100)",
            name="relevance_score",
        ),
        Index("ix_resume_job_mappings_job_id", "job_id"),
    )

    resume_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    selected_skill_ids: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    selected_project_ids: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    selected_experience_ids: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    keyword_priority_map: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    relevance_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)

    resume: Mapped[Resume] = relationship(back_populates="job_mappings")


class GeneratedDocument(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Factual generated resume/cover-letter artifacts (`job_id` FK added in `0003`)."""

    __tablename__ = "generated_documents"
    __table_args__ = (
        CheckConstraint(
            "doc_type IN ('RESUME_DOCX', 'RESUME_PDF', "
            "'COVER_LETTER_DOCX', 'COVER_LETTER_PDF')",
            name="doc_type",
        ),
        CheckConstraint("file_size_bytes > 0", name="file_size"),
        CheckConstraint(_MIME_CHECK_SQL, name="mime_type"),
        CheckConstraint(
            _MODE_CHECK_SQL_TEMPLATE.format(col="generation_mode"),
            name="generation_mode",
        ),
        Index(
            "ix_generated_documents_candidate_job",
            "candidate_id",
            "job_id",
            desc("created_at"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index("ix_generated_documents_job_id", "job_id"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    doc_type: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    target_role: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_hash: Mapped[str] = mapped_column(Text, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(Text, nullable=False)
    template_key: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="calm_ats_v1",
        server_default=text("'calm_ats_v1'"),
    )
    generation_mode: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=AnalyzerGenerationMode.DETERMINISTIC.value,
        server_default=text("'DETERMINISTIC'"),
    )
    factual_verification_passed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    factual_verification_report: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
