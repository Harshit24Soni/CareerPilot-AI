"""Phase 1 schema: 9 Candidate tables (incl. CandidateAchievement) and 6 Resume tables.

Revision ID: 0002_candidate_and_resume_schema
Revises: 0001_initial_core_schema
Create Date: 2026-12-01 00:12:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_candidate_and_resume_schema"
down_revision: str | Sequence[str] | None = "0001_initial_core_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ORIGIN_CHECK = (
    "origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED')"
)
_MIME_CHECK = (
    "mime_type IN ('application/pdf', "
    "'application/vnd.openxmlformats-officedocument.wordprocessingml.document')"
)
_MODE_CHECK_FMT = "{col} IN ('DETERMINISTIC', 'OLLAMA', 'GEMINI', 'HYBRID')"


def _uuid_pk() -> sa.Column[object]:
    return sa.Column(
        "id",
        postgresql.UUID(as_uuid=True),
        server_default=sa.text("gen_random_uuid()"),
        nullable=False,
    )


def _provenance_columns() -> tuple[sa.Column[object], ...]:
    return (
        sa.Column(
            "origin",
            sa.Text(),
            server_default=sa.text("'USER_ENTERED'"),
            nullable=False,
        ),
        sa.Column(
            "is_verified",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
    )


def _provenance_checks(table_name: str) -> tuple[sa.CheckConstraint, ...]:
    return (
        sa.CheckConstraint(_ORIGIN_CHECK, name=f"ck_{table_name}_origin"),
        sa.CheckConstraint(
            "is_verified = FALSE OR verified_at IS NOT NULL",
            name=f"ck_{table_name}_verified_at",
        ),
    )


def _timestamps() -> tuple[sa.Column[object], ...]:
    return (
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
    )


def upgrade() -> None:
    # 1. candidate_profiles (must exist before resumes and candidate_* children)
    op.create_table(
        "candidate_profiles",
        _uuid_pk(),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("current_city", sa.Text(), nullable=True),
        sa.Column("current_state", sa.Text(), nullable=True),
        sa.Column(
            "country",
            sa.Text(),
            server_default=sa.text("'India'"),
            nullable=False,
        ),
        sa.Column("headline", sa.Text(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("github_url", sa.Text(), nullable=True),
        sa.Column("portfolio_url", sa.Text(), nullable=True),
        sa.Column("linkedin_url", sa.Text(), nullable=True),
        *_provenance_columns(),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_profiles"),
        sa.UniqueConstraint("email", name="uq_candidate_profiles_email"),
        *_provenance_checks("candidate_profiles"),
    )
    op.create_index(
        "uq_candidate_profiles_single_active",
        "candidate_profiles",
        ["is_active"],
        unique=True,
        postgresql_where=sa.text("is_active = TRUE"),
    )

    # 2. resumes (created before qualification child tables so source_resume_id FK resolves)
    op.create_table(
        "resumes",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version_label", sa.Text(), nullable=False),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("file_hash", sa.Text(), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("mime_type", sa.Text(), nullable=False),
        sa.Column(
            "is_master",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "parse_status",
            sa.Text(),
            server_default=sa.text("'PENDING'"),
            nullable=False,
        ),
        sa.Column("parsed_text", sa.Text(), nullable=True),
        sa.Column("parsed_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("parse_error", sa.Text(), nullable=True),
        sa.Column("parsed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("file_purged_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_resumes"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_resumes_candidate_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "file_size_bytes > 0 AND file_size_bytes <= 10485760",
            name="ck_resumes_file_size",
        ),
        sa.CheckConstraint(_MIME_CHECK, name="ck_resumes_mime_type"),
        sa.CheckConstraint(
            "parse_status IN ('PENDING', 'PARSING', 'PARSED', 'FAILED')",
            name="ck_resumes_parse_status",
        ),
    )
    op.create_index(
        "uq_resumes_single_active_master",
        "resumes",
        ["candidate_id"],
        unique=True,
        postgresql_where=sa.text(
            "is_master = TRUE AND archived_at IS NULL AND deleted_at IS NULL"
        ),
    )
    op.create_index(
        "ix_resumes_candidate_created",
        "resumes",
        ["candidate_id", sa.desc("created_at")],
    )
    op.create_index(
        "ix_resumes_candidate_hash",
        "resumes",
        ["candidate_id", "file_hash"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # 3. candidate_preferences (1:1)
    op.create_table(
        "candidate_preferences",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "target_roles",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "preferred_locations",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "workplace_types",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[\"REMOTE\",\"HYBRID\",\"ONSITE\"]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "preferred_employment_types",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[\"INTERNSHIP\",\"FRESHER\"]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "ppo_priority",
            sa.Text(),
            server_default=sa.text("'HIGH'"),
            nullable=False,
        ),
        sa.Column("min_stipend_inr", sa.Integer(), nullable=True),
        sa.Column("min_salary_inr", sa.Integer(), nullable=True),
        sa.Column(
            "preferred_start_from",
            sa.Date(),
            server_default=sa.text("DATE '2027-01-01'"),
            nullable=True,
        ),
        sa.Column(
            "preferred_start_to",
            sa.Date(),
            server_default=sa.text("DATE '2027-04-30'"),
            nullable=True,
        ),
        sa.Column(
            "willing_to_continue_beyond_april",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "willing_to_relocate",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        *_provenance_columns(),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_preferences"),
        sa.UniqueConstraint("candidate_id", name="uq_candidate_preferences_candidate_id"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_preferences_candidate_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "ppo_priority IN ('REQUIRED', 'HIGH', 'MEDIUM', 'LOW')",
            name="ck_candidate_preferences_ppo_priority",
        ),
        sa.CheckConstraint(
            "min_stipend_inr IS NULL OR min_stipend_inr >= 0",
            name="ck_candidate_preferences_min_stipend_inr",
        ),
        sa.CheckConstraint(
            "min_salary_inr IS NULL OR min_salary_inr >= 0",
            name="ck_candidate_preferences_min_salary_inr",
        ),
        sa.CheckConstraint(
            "preferred_start_to IS NULL OR preferred_start_from IS NULL "
            "OR preferred_start_to >= preferred_start_from",
            name="ck_candidate_preferences_window",
        ),
        *_provenance_checks("candidate_preferences"),
    )

    # 4. candidate_availability
    op.create_table(
        "candidate_availability",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("window_type", sa.Text(), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column(
            "is_available",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("exam_name", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        *_provenance_columns(),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_availability"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_availability_candidate_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "window_type IN ('INTERNSHIP_WINDOW', 'EXAM_BLACKOUT', 'NOTICE_PERIOD', "
            "'AVAILABLE_FROM', 'CONTINUATION_WINDOW')",
            name="ck_candidate_availability_window_type",
        ),
        sa.CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_candidate_availability_dates",
        ),
        *_provenance_checks("candidate_availability"),
    )
    op.create_index(
        "ix_candidate_availability_candidate_dates",
        "candidate_availability",
        ["candidate_id", "start_date", "end_date"],
    )

    # 5. candidate_skills
    op.create_table(
        "candidate_skills",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("skill_name", sa.Text(), nullable=False),
        sa.Column("normalized_name", sa.Text(), nullable=False),
        sa.Column(
            "category",
            sa.Text(),
            server_default=sa.text("'TECHNICAL'"),
            nullable=False,
        ),
        sa.Column(
            "proficiency",
            sa.Text(),
            server_default=sa.text("'INTERMEDIATE'"),
            nullable=False,
        ),
        sa.Column("years_experience", sa.Numeric(4, 1), nullable=True),
        sa.Column(
            "is_primary",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        *_provenance_columns(),
        sa.Column("source_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_skills"),
        sa.UniqueConstraint(
            "candidate_id",
            "normalized_name",
            name="uq_candidate_skills_candidate_norm",
        ),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_skills_candidate_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_resume_id"],
            ["resumes.id"],
            name="fk_candidate_skills_source_resume_id",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "category IN ('LANGUAGE', 'FRAMEWORK', 'DATABASE', 'CLOUD_DEVOPS', "
            "'AI_ML', 'TOOL', 'TECHNICAL', 'SOFT_SKILL')",
            name="ck_candidate_skills_category",
        ),
        sa.CheckConstraint(
            "proficiency IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT')",
            name="ck_candidate_skills_proficiency",
        ),
        sa.CheckConstraint(
            "years_experience IS NULL OR years_experience >= 0",
            name="ck_candidate_skills_years_experience",
        ),
        *_provenance_checks("candidate_skills"),
    )
    op.create_index(
        "ix_candidate_skills_verified",
        "candidate_skills",
        ["candidate_id", "is_verified"],
    )

    # 6. candidate_projects
    op.create_table(
        "candidate_projects",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=True),
        sa.Column(
            "tech_stack",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "highlights",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("repo_url", sa.Text(), nullable=True),
        sa.Column("live_url", sa.Text(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column(
            "is_current",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        *_provenance_columns(),
        sa.Column("source_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_projects"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_projects_candidate_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_resume_id"],
            ["resumes.id"],
            name="fk_candidate_projects_source_resume_id",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="ck_candidate_projects_dates",
        ),
        *_provenance_checks("candidate_projects"),
    )
    op.create_index(
        "ix_candidate_projects_candidate",
        "candidate_projects",
        ["candidate_id", "is_verified"],
    )

    # 7. candidate_education
    op.create_table(
        "candidate_education",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("degree", sa.Text(), nullable=False),
        sa.Column("field_of_study", sa.Text(), nullable=True),
        sa.Column("institution", sa.Text(), nullable=False),
        sa.Column("batch_label", sa.Text(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("graduation_date", sa.Date(), nullable=True),
        sa.Column(
            "is_current",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("cgpa", sa.Numeric(4, 2), nullable=True),
        sa.Column("percentage", sa.Numeric(5, 2), nullable=True),
        sa.Column(
            "active_backlogs",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        *_provenance_columns(),
        sa.Column("source_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_education"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_education_candidate_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_resume_id"],
            ["resumes.id"],
            name="fk_candidate_education_source_resume_id",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 10)",
            name="ck_candidate_education_cgpa",
        ),
        sa.CheckConstraint(
            "percentage IS NULL OR (percentage >= 0 AND percentage <= 100)",
            name="ck_candidate_education_percentage",
        ),
        sa.CheckConstraint(
            "active_backlogs >= 0",
            name="ck_candidate_education_active_backlogs",
        ),
        sa.CheckConstraint(
            "graduation_date IS NULL OR start_date IS NULL OR graduation_date >= start_date",
            name="ck_candidate_education_dates",
        ),
        *_provenance_checks("candidate_education"),
    )
    op.create_index(
        "ix_candidate_education_candidate",
        "candidate_education",
        ["candidate_id", "is_verified"],
    )

    # 8. candidate_experience
    op.create_table(
        "candidate_experience",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_name", sa.Text(), nullable=False),
        sa.Column("role_title", sa.Text(), nullable=False),
        sa.Column(
            "employment_type",
            sa.Text(),
            server_default=sa.text("'INTERNSHIP'"),
            nullable=False,
        ),
        sa.Column("location", sa.Text(), nullable=True),
        sa.Column(
            "workplace_type",
            sa.Text(),
            server_default=sa.text("'UNSPECIFIED'"),
            nullable=False,
        ),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column(
            "is_current",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "highlights",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        *_provenance_columns(),
        sa.Column("source_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_experience"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_experience_candidate_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_resume_id"],
            ["resumes.id"],
            name="fk_candidate_experience_source_resume_id",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "employment_type IN ('INTERNSHIP', 'FULL_TIME', 'PART_TIME', "
            "'CONTRACT', 'FREELANCE', 'OPEN_SOURCE')",
            name="ck_candidate_experience_employment_type",
        ),
        sa.CheckConstraint(
            "workplace_type IN ('REMOTE', 'HYBRID', 'ONSITE', 'UNSPECIFIED')",
            name="ck_candidate_experience_workplace_type",
        ),
        sa.CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_candidate_experience_dates",
        ),
        *_provenance_checks("candidate_experience"),
    )
    op.create_index(
        "ix_candidate_experience_candidate",
        "candidate_experience",
        ["candidate_id", "is_verified"],
    )

    # 9. candidate_certifications
    op.create_table(
        "candidate_certifications",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("issuer", sa.Text(), nullable=False),
        sa.Column("credential_id", sa.Text(), nullable=True),
        sa.Column("credential_url", sa.Text(), nullable=True),
        sa.Column("issued_date", sa.Date(), nullable=True),
        sa.Column("expires_date", sa.Date(), nullable=True),
        *_provenance_columns(),
        sa.Column("source_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_certifications"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_certifications_candidate_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_resume_id"],
            ["resumes.id"],
            name="fk_candidate_certifications_source_resume_id",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "expires_date IS NULL OR issued_date IS NULL OR expires_date >= issued_date",
            name="ck_candidate_certifications_dates",
        ),
        *_provenance_checks("candidate_certifications"),
    )
    op.create_index(
        "ix_candidate_certifications_candidate",
        "candidate_certifications",
        ["candidate_id", "is_verified"],
    )

    # 10. candidate_achievements (ADR-007)
    op.create_table(
        "candidate_achievements",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column(
            "category",
            sa.Text(),
            server_default=sa.text("'AWARD'"),
            nullable=False,
        ),
        sa.Column("issuer", sa.Text(), nullable=True),
        sa.Column("achieved_date", sa.Date(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        *_provenance_columns(),
        sa.Column("source_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_achievements"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_candidate_achievements_candidate_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_resume_id"],
            ["resumes.id"],
            name="fk_candidate_achievements_source_resume_id",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "category IN ('AWARD', 'HACKATHON', 'COMPETITION', 'SCHOLARSHIP', "
            "'PUBLICATION', 'OPEN_SOURCE', 'LEADERSHIP', 'OTHER')",
            name="ck_candidate_achievements_category",
        ),
        *_provenance_checks("candidate_achievements"),
    )
    op.create_index(
        "ix_candidate_achievements_candidate",
        "candidate_achievements",
        ["candidate_id", "is_verified"],
    )

    # 11. resume_sections
    op.create_table(
        "resume_sections",
        _uuid_pk(),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_type", sa.Text(), nullable=False),
        sa.Column("heading", sa.Text(), nullable=False),
        sa.Column(
            "display_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("raw_content", sa.Text(), nullable=False),
        sa.Column("structured_content", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_resume_sections"),
        sa.ForeignKeyConstraint(
            ["resume_id"],
            ["resumes.id"],
            name="fk_resume_sections_resume_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "section_type IN ('SUMMARY', 'EDUCATION', 'EXPERIENCE', 'PROJECTS', "
            "'SKILLS', 'CERTIFICATIONS', 'ACHIEVEMENTS', 'OTHER')",
            name="ck_resume_sections_section_type",
        ),
    )
    op.create_index(
        "ix_resume_sections_resume_order",
        "resume_sections",
        ["resume_id", "display_order"],
    )

    # 12. resume_skills (append-only, no updated_at)
    op.create_table(
        "resume_skills",
        _uuid_pk(),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("skill_name", sa.Text(), nullable=False),
        sa.Column("normalized_name", sa.Text(), nullable=False),
        sa.Column("section_type", sa.Text(), nullable=True),
        sa.Column(
            "confidence",
            sa.Numeric(4, 3),
            server_default=sa.text("1.000"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_resume_skills"),
        sa.UniqueConstraint(
            "resume_id",
            "normalized_name",
            name="uq_resume_skills_resume_norm",
        ),
        sa.ForeignKeyConstraint(
            ["resume_id"],
            ["resumes.id"],
            name="fk_resume_skills_resume_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="ck_resume_skills_confidence",
        ),
    )

    # 13. resume_analyses (append-only, no updated_at; job_id FK added in 0003)
    op.create_table(
        "resume_analyses",
        _uuid_pk(),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("target_role", sa.Text(), nullable=True),
        sa.Column("ats_score", sa.Numeric(5, 2), nullable=True),
        sa.Column(
            "ats_keywords",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "matched_keywords",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "missing_keywords",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "recommendations",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "missing_profile_fields",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "analyzer_mode",
            sa.Text(),
            server_default=sa.text("'DETERMINISTIC'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_resume_analyses"),
        sa.ForeignKeyConstraint(
            ["resume_id"],
            ["resumes.id"],
            name="fk_resume_analyses_resume_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "ats_score IS NULL OR (ats_score >= 0 AND ats_score <= 100)",
            name="ck_resume_analyses_ats_score",
        ),
        sa.CheckConstraint(
            _MODE_CHECK_FMT.format(col="analyzer_mode"),
            name="ck_resume_analyses_analyzer_mode",
        ),
    )
    op.create_index(
        "ix_resume_analyses_resume_job",
        "resume_analyses",
        ["resume_id", "job_id", sa.desc("created_at")],
    )
    op.create_index("ix_resume_analyses_job_id", "resume_analyses", ["job_id"])

    # 14. resume_job_mappings (job_id FK added in 0003)
    op.create_table(
        "resume_job_mappings",
        _uuid_pk(),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "selected_skill_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "selected_project_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "selected_experience_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "keyword_priority_map",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("relevance_score", sa.Numeric(5, 2), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_resume_job_mappings"),
        sa.UniqueConstraint("resume_id", "job_id", name="uq_resume_job_mappings_resume_job"),
        sa.ForeignKeyConstraint(
            ["resume_id"],
            ["resumes.id"],
            name="fk_resume_job_mappings_resume_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "relevance_score IS NULL OR (relevance_score >= 0 AND relevance_score <= 100)",
            name="ck_resume_job_mappings_relevance_score",
        ),
    )
    op.create_index("ix_resume_job_mappings_job_id", "resume_job_mappings", ["job_id"])

    # 15. generated_documents (job_id FK added in 0003)
    op.create_table(
        "generated_documents",
        _uuid_pk(),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("doc_type", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("target_role", sa.Text(), nullable=True),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("file_hash", sa.Text(), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("mime_type", sa.Text(), nullable=False),
        sa.Column(
            "template_key",
            sa.Text(),
            server_default=sa.text("'calm_ats_v1'"),
            nullable=False,
        ),
        sa.Column(
            "generation_mode",
            sa.Text(),
            server_default=sa.text("'DETERMINISTIC'"),
            nullable=False,
        ),
        sa.Column(
            "factual_verification_passed",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "factual_verification_report",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_generated_documents"),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            name="fk_generated_documents_candidate_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_resume_id"],
            ["resumes.id"],
            name="fk_generated_documents_source_resume_id",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "doc_type IN ('RESUME_DOCX', 'RESUME_PDF', "
            "'COVER_LETTER_DOCX', 'COVER_LETTER_PDF')",
            name="ck_generated_documents_doc_type",
        ),
        sa.CheckConstraint("file_size_bytes > 0", name="ck_generated_documents_file_size"),
        sa.CheckConstraint(_MIME_CHECK, name="ck_generated_documents_mime_type"),
        sa.CheckConstraint(
            _MODE_CHECK_FMT.format(col="generation_mode"),
            name="ck_generated_documents_generation_mode",
        ),
    )
    op.create_index(
        "ix_generated_documents_candidate_job",
        "generated_documents",
        ["candidate_id", "job_id", sa.desc("created_at")],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index("ix_generated_documents_job_id", "generated_documents", ["job_id"])


def downgrade() -> None:
    op.drop_index("ix_generated_documents_job_id", table_name="generated_documents")
    op.drop_index("ix_generated_documents_candidate_job", table_name="generated_documents")
    op.drop_table("generated_documents")

    op.drop_index("ix_resume_job_mappings_job_id", table_name="resume_job_mappings")
    op.drop_table("resume_job_mappings")

    op.drop_index("ix_resume_analyses_job_id", table_name="resume_analyses")
    op.drop_index("ix_resume_analyses_resume_job", table_name="resume_analyses")
    op.drop_table("resume_analyses")

    op.drop_table("resume_skills")

    op.drop_index("ix_resume_sections_resume_order", table_name="resume_sections")
    op.drop_table("resume_sections")

    op.drop_index("ix_candidate_achievements_candidate", table_name="candidate_achievements")
    op.drop_table("candidate_achievements")

    op.drop_index("ix_candidate_certifications_candidate", table_name="candidate_certifications")
    op.drop_table("candidate_certifications")

    op.drop_index("ix_candidate_experience_candidate", table_name="candidate_experience")
    op.drop_table("candidate_experience")

    op.drop_index("ix_candidate_education_candidate", table_name="candidate_education")
    op.drop_table("candidate_education")

    op.drop_index("ix_candidate_projects_candidate", table_name="candidate_projects")
    op.drop_table("candidate_projects")

    op.drop_index("ix_candidate_skills_verified", table_name="candidate_skills")
    op.drop_table("candidate_skills")

    op.drop_index(
        "ix_candidate_availability_candidate_dates",
        table_name="candidate_availability",
    )
    op.drop_table("candidate_availability")

    op.drop_table("candidate_preferences")

    op.drop_index("ix_resumes_candidate_hash", table_name="resumes")
    op.drop_index("ix_resumes_candidate_created", table_name="resumes")
    op.drop_index("uq_resumes_single_active_master", table_name="resumes")
    op.drop_table("resumes")

    op.drop_index("uq_candidate_profiles_single_active", table_name="candidate_profiles")
    op.drop_table("candidate_profiles")
