"""SQLAlchemy 2.0 ORM models for the 9 Candidate domain tables (Phase 1)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models_base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class CandidateOrigin(StrEnum):
    """Provenance categories distinguishing seeded, user-entered, and extracted data."""

    SYSTEM_SEEDED = "SYSTEM_SEEDED"
    USER_ENTERED = "USER_ENTERED"
    RESUME_EXTRACTED = "RESUME_EXTRACTED"
    AI_SUGGESTED = "AI_SUGGESTED"


class PpoPriority(StrEnum):
    REQUIRED = "REQUIRED"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AvailabilityWindowType(StrEnum):
    INTERNSHIP_WINDOW = "INTERNSHIP_WINDOW"
    EXAM_BLACKOUT = "EXAM_BLACKOUT"
    NOTICE_PERIOD = "NOTICE_PERIOD"
    AVAILABLE_FROM = "AVAILABLE_FROM"
    CONTINUATION_WINDOW = "CONTINUATION_WINDOW"


class SkillCategory(StrEnum):
    LANGUAGE = "LANGUAGE"
    FRAMEWORK = "FRAMEWORK"
    DATABASE = "DATABASE"
    CLOUD_DEVOPS = "CLOUD_DEVOPS"
    AI_ML = "AI_ML"
    TOOL = "TOOL"
    TECHNICAL = "TECHNICAL"
    SOFT_SKILL = "SOFT_SKILL"


class SkillProficiency(StrEnum):
    BEGINNER = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED = "ADVANCED"
    EXPERT = "EXPERT"


class EmploymentType(StrEnum):
    INTERNSHIP = "INTERNSHIP"
    FULL_TIME = "FULL_TIME"
    PART_TIME = "PART_TIME"
    CONTRACT = "CONTRACT"
    FREELANCE = "FREELANCE"
    OPEN_SOURCE = "OPEN_SOURCE"


class WorkplaceType(StrEnum):
    REMOTE = "REMOTE"
    HYBRID = "HYBRID"
    ONSITE = "ONSITE"
    UNSPECIFIED = "UNSPECIFIED"


class AchievementCategory(StrEnum):
    AWARD = "AWARD"
    HACKATHON = "HACKATHON"
    COMPETITION = "COMPETITION"
    SCHOLARSHIP = "SCHOLARSHIP"
    PUBLICATION = "PUBLICATION"
    OPEN_SOURCE = "OPEN_SOURCE"
    LEADERSHIP = "LEADERSHIP"
    OTHER = "OTHER"


_ORIGIN_CHECK_SQL = (
    "origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED')"
)


def _provenance_checks() -> tuple[CheckConstraint, CheckConstraint]:
    """Return fresh origin and verified_at CHECK constraints per candidate table."""
    return (
        CheckConstraint(_ORIGIN_CHECK_SQL, name="origin"),
        CheckConstraint("is_verified = FALSE OR verified_at IS NOT NULL", name="verified_at"),
    )


class CandidateProvenanceMixin:
    """Shared provenance (`origin`) and explicit human verification columns."""

    origin: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=CandidateOrigin.USER_ENTERED.value,
        server_default=text("'USER_ENTERED'"),
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )


class SourceResumeProvenanceMixin:
    """Nullable attribution link to the uploaded resume (`ON DELETE SET NULL`)."""

    source_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
        default=None,
    )


def _default_workplace_types() -> list[str]:
    return ["REMOTE", "HYBRID", "ONSITE"]


def _default_employment_types() -> list[str]:
    return ["INTERNSHIP", "FRESHER"]


def _default_start_from() -> date:
    return date(2027, 1, 1)


def _default_start_to() -> date:
    return date(2027, 4, 30)


class CandidateProfile(UUIDPrimaryKeyMixin, CandidateProvenanceMixin, TimestampMixin, Base):
    """Master single-user candidate identity profile."""

    __tablename__ = "candidate_profiles"
    __table_args__ = (
        UniqueConstraint("email", name="uq_candidate_profiles_email"),
        *_provenance_checks(),
        Index(
            "uq_candidate_profiles_single_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active = TRUE"),
        ),
    )

    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    phone: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_city: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_state: Mapped[str | None] = mapped_column(Text, nullable=True)
    country: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="India",
        server_default=text("'India'"),
    )
    headline: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    github_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    portfolio_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    preferences: Mapped[CandidatePreference | None] = relationship(
        back_populates="candidate",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    availabilities: Mapped[list[CandidateAvailability]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    skills: Mapped[list[CandidateSkill]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    projects: Mapped[list[CandidateProject]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    educations: Mapped[list[CandidateEducation]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    experiences: Mapped[list[CandidateExperience]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    certifications: Mapped[list[CandidateCertification]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    achievements: Mapped[list[CandidateAchievement]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CandidatePreference(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    TimestampMixin,
    Base,
):
    """1:1 candidate role, location, PPO, and Jan-Apr 2027 start window preferences."""

    __tablename__ = "candidate_preferences"
    __table_args__ = (
        CheckConstraint(
            "ppo_priority IN ('REQUIRED', 'HIGH', 'MEDIUM', 'LOW')",
            name="ppo_priority",
        ),
        CheckConstraint(
            "min_stipend_inr IS NULL OR min_stipend_inr >= 0",
            name="min_stipend_inr",
        ),
        CheckConstraint(
            "min_salary_inr IS NULL OR min_salary_inr >= 0",
            name="min_salary_inr",
        ),
        CheckConstraint(
            "preferred_start_to IS NULL OR preferred_start_from IS NULL "
            "OR preferred_start_to >= preferred_start_from",
            name="window",
        ),
        *_provenance_checks(),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    target_roles: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    preferred_locations: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    workplace_types: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=_default_workplace_types,
        server_default=text("'[\"REMOTE\",\"HYBRID\",\"ONSITE\"]'::jsonb"),
    )
    preferred_employment_types: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=_default_employment_types,
        server_default=text("'[\"INTERNSHIP\",\"FRESHER\"]'::jsonb"),
    )
    ppo_priority: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=PpoPriority.HIGH.value,
        server_default=text("'HIGH'"),
    )
    min_stipend_inr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    min_salary_inr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    preferred_start_from: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        default=_default_start_from,
        server_default=text("DATE '2027-01-01'"),
    )
    preferred_start_to: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        default=_default_start_to,
        server_default=text("DATE '2027-04-30'"),
    )
    willing_to_continue_beyond_april: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    willing_to_relocate: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    candidate: Mapped[CandidateProfile] = relationship(back_populates="preferences")


class CandidateAvailability(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    TimestampMixin,
    Base,
):
    """Availability windows and academic exam blackouts."""

    __tablename__ = "candidate_availability"
    __table_args__ = (
        CheckConstraint(
            "window_type IN ('INTERNSHIP_WINDOW', 'EXAM_BLACKOUT', 'NOTICE_PERIOD', "
            "'AVAILABLE_FROM', 'CONTINUATION_WINDOW')",
            name="window_type",
        ),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="dates"),
        *_provenance_checks(),
        Index(
            "ix_candidate_availability_candidate_dates",
            "candidate_id",
            "start_date",
            "end_date",
        ),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    window_type: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    exam_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    candidate: Mapped[CandidateProfile] = relationship(back_populates="availabilities")


class CandidateSkill(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    SourceResumeProvenanceMixin,
    TimestampMixin,
    Base,
):
    """Candidate technical or soft skills with normalized deduplication key."""

    __tablename__ = "candidate_skills"
    __table_args__ = (
        UniqueConstraint(
            "candidate_id",
            "normalized_name",
            name="uq_candidate_skills_candidate_norm",
        ),
        CheckConstraint(
            "category IN ('LANGUAGE', 'FRAMEWORK', 'DATABASE', 'CLOUD_DEVOPS', "
            "'AI_ML', 'TOOL', 'TECHNICAL', 'SOFT_SKILL')",
            name="category",
        ),
        CheckConstraint(
            "proficiency IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT')",
            name="proficiency",
        ),
        CheckConstraint(
            "years_experience IS NULL OR years_experience >= 0",
            name="years_experience",
        ),
        *_provenance_checks(),
        Index("ix_candidate_skills_verified", "candidate_id", "is_verified"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill_name: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=SkillCategory.TECHNICAL.value,
        server_default=text("'TECHNICAL'"),
    )
    proficiency: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=SkillProficiency.INTERMEDIATE.value,
        server_default=text("'INTERMEDIATE'"),
    )
    years_experience: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    candidate: Mapped[CandidateProfile] = relationship(back_populates="skills")


class CandidateProject(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    SourceResumeProvenanceMixin,
    TimestampMixin,
    Base,
):
    """Candidate projects used for factual matching and resume generation."""

    __tablename__ = "candidate_projects"
    __table_args__ = (
        CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="dates",
        ),
        *_provenance_checks(),
        Index("ix_candidate_projects_candidate", "candidate_id", "is_verified"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str | None] = mapped_column(Text, nullable=True)
    tech_stack: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    highlights: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    repo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    live_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    candidate: Mapped[CandidateProfile] = relationship(back_populates="projects")


class CandidateEducation(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    SourceResumeProvenanceMixin,
    TimestampMixin,
    Base,
):
    """Academic records (B.Tech CSE 2023-2027, CGPA, active backlogs)."""

    __tablename__ = "candidate_education"
    __table_args__ = (
        CheckConstraint("cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 10)", name="cgpa"),
        CheckConstraint(
            "percentage IS NULL OR (percentage >= 0 AND percentage <= 100)",
            name="percentage",
        ),
        CheckConstraint(
            "active_backlogs IS NULL OR active_backlogs >= 0",
            name="active_backlogs",
        ),
        CheckConstraint(
            "expected_graduation_month IS NULL OR "
            "(expected_graduation_month >= 1 AND expected_graduation_month <= 12)",
            name="expected_graduation_month",
        ),
        CheckConstraint(
            "expected_graduation_year IS NULL OR "
            "(expected_graduation_year >= 1950 AND expected_graduation_year <= 2100)",
            name="expected_graduation_year",
        ),
        CheckConstraint(
            "graduation_date IS NULL OR start_date IS NULL OR graduation_date >= start_date",
            name="dates",
        ),
        *_provenance_checks(),
        Index("ix_candidate_education_candidate", "candidate_id", "is_verified"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    degree: Mapped[str] = mapped_column(Text, nullable=False)
    field_of_study: Mapped[str | None] = mapped_column(Text, nullable=True)
    institution: Mapped[str] = mapped_column(Text, nullable=False)
    batch_label: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    graduation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expected_graduation_month: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expected_graduation_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_current: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    cgpa: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    percentage: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    active_backlogs: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
    )

    candidate: Mapped[CandidateProfile] = relationship(back_populates="educations")


class CandidateExperience(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    SourceResumeProvenanceMixin,
    TimestampMixin,
    Base,
):
    """Internships, part-time roles, open-source, or employment history."""

    __tablename__ = "candidate_experience"
    __table_args__ = (
        CheckConstraint(
            "employment_type IN ('INTERNSHIP', 'FULL_TIME', 'PART_TIME', "
            "'CONTRACT', 'FREELANCE', 'OPEN_SOURCE')",
            name="employment_type",
        ),
        CheckConstraint(
            "workplace_type IN ('REMOTE', 'HYBRID', 'ONSITE', 'UNSPECIFIED')",
            name="workplace_type",
        ),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="dates"),
        *_provenance_checks(),
        Index("ix_candidate_experience_candidate", "candidate_id", "is_verified"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    company_name: Mapped[str] = mapped_column(Text, nullable=False)
    role_title: Mapped[str] = mapped_column(Text, nullable=False)
    employment_type: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=EmploymentType.INTERNSHIP.value,
        server_default=text("'INTERNSHIP'"),
    )
    location: Mapped[str | None] = mapped_column(Text, nullable=True)
    workplace_type: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=WorkplaceType.UNSPECIFIED.value,
        server_default=text("'UNSPECIFIED'"),
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    highlights: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    candidate: Mapped[CandidateProfile] = relationship(back_populates="experiences")


class CandidateCertification(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    SourceResumeProvenanceMixin,
    TimestampMixin,
    Base,
):
    """Candidate credentials and verifiable certifications."""

    __tablename__ = "candidate_certifications"
    __table_args__ = (
        CheckConstraint(
            "expires_date IS NULL OR issued_date IS NULL OR expires_date >= issued_date",
            name="dates",
        ),
        *_provenance_checks(),
        Index("ix_candidate_certifications_candidate", "candidate_id", "is_verified"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    issuer: Mapped[str] = mapped_column(Text, nullable=False)
    credential_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    credential_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    issued_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expires_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    candidate: Mapped[CandidateProfile] = relationship(back_populates="certifications")


class CandidateAchievement(
    UUIDPrimaryKeyMixin,
    CandidateProvenanceMixin,
    SourceResumeProvenanceMixin,
    TimestampMixin,
    Base,
):
    """Normalized candidate awards, hackathons, competitions, and honors (ADR-007)."""

    __tablename__ = "candidate_achievements"
    __table_args__ = (
        CheckConstraint(
            "category IN ('AWARD', 'HACKATHON', 'COMPETITION', 'SCHOLARSHIP', "
            "'PUBLICATION', 'OPEN_SOURCE', 'LEADERSHIP', 'OTHER')",
            name="category",
        ),
        *_provenance_checks(),
        Index("ix_candidate_achievements_candidate", "candidate_id", "is_verified"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=AchievementCategory.AWARD.value,
        server_default=text("'AWARD'"),
    )
    issuer: Mapped[str | None] = mapped_column(Text, nullable=True)
    achieved_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(Text, nullable=True)

    candidate: Mapped[CandidateProfile] = relationship(back_populates="achievements")
