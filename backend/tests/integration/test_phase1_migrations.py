"""Integration and schema contract tests for Phase 1 SQLAlchemy models & Alembic 0002."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.core.settings_model  # noqa: F401
import app.modules.audit.models  # noqa: F401
import app.modules.candidate.models  # noqa: F401
import app.modules.notifications.models  # noqa: F401
import app.modules.resume.models  # noqa: F401
from alembic import command
from app.core.config import Settings, extract_database_name, normalize_postgres_url
from app.core.models_base import Base
from app.modules.candidate.models import (
    AchievementCategory,
    CandidateAchievement,
    CandidateEducation,
    CandidateOrigin,
    CandidatePreference,
    CandidateProfile,
    CandidateSkill,
)
from app.modules.candidate.seed import seed_initial_candidate_profile
from app.modules.resume.models import (
    MAX_RESUME_FILE_SIZE_BYTES,
    GeneratedDocType,
    GeneratedDocument,
    Resume,
    ResumeMimeType,
    ResumeParseStatus,
)

EXPECTED_PHASE0_TABLES = frozenset(
    {
        "system_settings",
        "audit_logs",
        "automation_runs",
        "automation_errors",
        "notifications",
    }
)

EXPECTED_PHASE1_CANDIDATE_TABLES = frozenset(
    {
        "candidate_profiles",
        "candidate_preferences",
        "candidate_availability",
        "candidate_skills",
        "candidate_projects",
        "candidate_education",
        "candidate_experience",
        "candidate_certifications",
        "candidate_achievements",
    }
)

EXPECTED_PHASE1_RESUME_TABLES = frozenset(
    {
        "resumes",
        "resume_sections",
        "resume_skills",
        "resume_analyses",
        "resume_job_mappings",
        "generated_documents",
    }
)

EXPECTED_PHASE1_TABLES = EXPECTED_PHASE1_CANDIDATE_TABLES | EXPECTED_PHASE1_RESUME_TABLES


def _backend_dir() -> Path:
    return Path(__file__).resolve().parents[2]


def _get_test_db_url(test_settings: Settings) -> str:
    raw = os.environ.get("TEST_DATABASE_URL", test_settings.test_database_url)
    normalized = normalize_postgres_url(raw)
    db_name = extract_database_name(normalized)
    if not db_name.endswith("_test"):
        pytest.fail(f"Unsafe test database name '{db_name}'; must end with '_test'.")
    return normalized


def _make_alembic_config(db_url: str) -> Config:
    backend_dir = _backend_dir()
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _test_engine(db_url: str):
    return create_engine(db_url, connect_args={"connect_timeout": 3})


def test_phase1_model_metadata_matches_locked_fifteen_tables() -> None:
    """Verify Base.metadata includes all 20 Phase 0+1 tables and ADR-007/ADR-008 columns."""
    expected_all = EXPECTED_PHASE0_TABLES | EXPECTED_PHASE1_TABLES
    assert set(Base.metadata.tables.keys()) == expected_all

    profile_table = Base.metadata.tables["candidate_profiles"]
    profile_cols = set(profile_table.columns.keys())
    assert "achievements" not in profile_cols
    assert profile_table.c.email.nullable is True
    assert {"origin", "is_verified", "verified_at"}.issubset(profile_cols)

    edu_table = Base.metadata.tables["candidate_education"]
    assert edu_table.c.active_backlogs.nullable is True
    assert {"expected_graduation_month", "expected_graduation_year"}.issubset(
        set(edu_table.columns.keys())
    )

    for table_name in EXPECTED_PHASE1_CANDIDATE_TABLES:
        cols = set(Base.metadata.tables[table_name].columns.keys())
        assert {"origin", "is_verified", "verified_at"}.issubset(cols), table_name

    for table_name in (
        "candidate_skills",
        "candidate_projects",
        "candidate_education",
        "candidate_experience",
        "candidate_certifications",
        "candidate_achievements",
    ):
        cols = set(Base.metadata.tables[table_name].columns.keys())
        assert "source_resume_id" in cols, table_name

    resume_cols = set(Base.metadata.tables["resumes"].columns.keys())
    assert {"file_purged_at", "deleted_at", "archived_at"}.issubset(resume_cols)

    for append_only_table in ("resume_skills", "resume_analyses"):
        assert "updated_at" not in set(Base.metadata.tables[append_only_table].columns.keys())


@pytest.mark.integration
def test_alembic_0002_roundtrip_and_zero_metadata_drift(test_settings: Settings) -> None:
    """Verify 0002+0003 upgrade -> check -> downgrade 0002 -> upgrade -> downgrade 0001 -> check."""
    db_url = _get_test_db_url(test_settings)
    cfg = _make_alembic_config(db_url)
    engine = _test_engine(db_url)

    try:
        command.upgrade(cfg, "head")
        command.downgrade(cfg, "0001_initial_core_schema")
        with engine.connect() as conn:
            tables_at_0001 = set(inspect(conn).get_table_names(schema="public"))
        assert tables_at_0001 == EXPECTED_PHASE0_TABLES | {"alembic_version"}

        command.upgrade(cfg, "head")
        with engine.connect() as conn:
            tables_at_head = set(inspect(conn).get_table_names(schema="public"))
        assert (
            tables_at_head
            == EXPECTED_PHASE0_TABLES | EXPECTED_PHASE1_TABLES | {"alembic_version"}
        )

        # Fails with AutogenerateDiffsDetected if any Phase 0/1 model drifts from 0003 head.
        command.check(cfg)

        # Verify clean incremental rollback 0003 -> 0002 and re-upgrade 0002 -> 0003.
        command.downgrade(cfg, "0002_candidate_and_resume_schema")
        command.upgrade(cfg, "head")
        command.check(cfg)

        command.downgrade(cfg, "0001_initial_core_schema")
        with engine.connect() as conn:
            tables_after_down = set(inspect(conn).get_table_names(schema="public"))
        assert not (EXPECTED_PHASE1_TABLES & tables_after_down)
        assert tables_after_down >= EXPECTED_PHASE0_TABLES

        command.upgrade(cfg, "head")
        command.check(cfg)
    finally:
        engine.dispose()


def _truncate_phase1_tables(engine) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE generated_documents, resume_job_mappings, resume_analyses, "
                "resume_skills, resume_sections, candidate_achievements, "
                "candidate_certifications, candidate_experience, candidate_education, "
                "candidate_projects, candidate_skills, candidate_availability, "
                "candidate_preferences, resumes, candidate_profiles CASCADE"
            )
        )


@pytest.fixture
def phase1_test_engine(test_settings: Settings):
    """Ensure `_test` DB is upgraded to head (`0003`) and candidate/resume tables are empty."""
    db_url = _get_test_db_url(test_settings)
    cfg = _make_alembic_config(db_url)
    command.upgrade(cfg, "head")
    engine = _test_engine(db_url)
    _truncate_phase1_tables(engine)
    try:
        yield engine
    finally:
        _truncate_phase1_tables(engine)
        engine.dispose()


@pytest.mark.integration
def test_candidate_provenance_and_verification_constraints(phase1_test_engine) -> None:
    """Verify origin enum checks, verified_at invariants, and single active profile guard."""
    with Session(phase1_test_engine) as session:
        profile = CandidateProfile(
            full_name="Test Candidate",
            email="test.candidate@example.edu",
            origin=CandidateOrigin.USER_ENTERED.value,
            is_active=True,
        )
        session.add(profile)
        session.commit()

        # uq_candidate_profiles_single_active blocks second active profile.
        second_active = CandidateProfile(
            full_name="Second Active",
            email="second@example.edu",
            is_active=True,
        )
        session.add(second_active)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Inactive secondary profiles with NULL email are allowed cleanly.
        inactive = CandidateProfile(
            full_name="Archived Candidate",
            email=None,
            is_active=False,
        )
        inactive_two = CandidateProfile(
            full_name="Archived Candidate Two",
            email=None,
            is_active=False,
        )
        session.add_all([inactive, inactive_two])
        session.commit()

        # Invalid origin rejected on CandidateProfile & CandidateAchievement.
        bad_origin_profile = CandidateProfile(
            full_name="Bad Origin",
            email="bad.origin@example.edu",
            origin="FABRICATED",
            is_active=False,
        )
        session.add(bad_origin_profile)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        bad_verified = CandidateAchievement(
            candidate_id=profile.id,
            title="Hackathon Winner",
            category=AchievementCategory.HACKATHON.value,
            origin=CandidateOrigin.RESUME_EXTRACTED.value,
            is_verified=True,
            verified_at=None,
        )
        session.add(bad_verified)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Valid verified achievement persists cleanly.
        valid_ach = CandidateAchievement(
            candidate_id=profile.id,
            title="Smart India Hackathon Finalist",
            category=AchievementCategory.HACKATHON.value,
            origin=CandidateOrigin.USER_ENTERED.value,
            is_verified=True,
            verified_at=datetime.now(UTC),
        )
        session.add(valid_ach)
        session.commit()

        # Education numeric, backlog & expected graduation bounds.
        bad_cgpa = CandidateEducation(
            candidate_id=profile.id,
            degree="B.Tech CSE",
            institution="Medicaps University",
            cgpa=Decimal("10.50"),
        )
        session.add(bad_cgpa)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        bad_backlogs = CandidateEducation(
            candidate_id=profile.id,
            degree="B.Tech CSE",
            institution="Medicaps University",
            active_backlogs=-1,
        )
        session.add(bad_backlogs)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        bad_grad_month = CandidateEducation(
            candidate_id=profile.id,
            degree="B.Tech CSE",
            institution="Medicaps University",
            expected_graduation_month=13,
            expected_graduation_year=2027,
        )
        session.add(bad_grad_month)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        bad_grad_year = CandidateEducation(
            candidate_id=profile.id,
            degree="B.Tech CSE",
            institution="Medicaps University",
            expected_graduation_month=6,
            expected_graduation_year=1900,
        )
        session.add(bad_grad_year)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Preferences window constraint (start_to < start_from).
        bad_window = CandidatePreference(
            candidate_id=profile.id,
            preferred_start_from=date(2027, 4, 30),
            preferred_start_to=date(2027, 1, 1),
        )
        session.add(bad_window)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Duplicate normalized skill for the same candidate fails.
        session.add(
            CandidateSkill(
                candidate_id=profile.id,
                skill_name="FastAPI",
                normalized_name="fastapi",
            )
        )
        session.commit()
        session.add(
            CandidateSkill(
                candidate_id=profile.id,
                skill_name="fastapi",
                normalized_name="fastapi",
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


@pytest.mark.integration
def test_resume_master_guard_file_bounds_and_provenance_nullification(
    phase1_test_engine,
) -> None:
    """Verify master resume partial unique index, upload size/mime bounds, and SET NULL."""
    with Session(phase1_test_engine) as session:
        profile = CandidateProfile(
            full_name="Resume Owner",
            email="owner@example.edu",
        )
        session.add(profile)
        session.commit()

        # Exceeding 10 MiB violates ck_resumes_file_size.
        oversized = Resume(
            candidate_id=profile.id,
            version_label="Too Big",
            original_filename="big.pdf",
            file_path=f"resumes/{profile.id}/{uuid.uuid4()}.pdf",
            file_hash="a" * 64,
            file_size_bytes=MAX_RESUME_FILE_SIZE_BYTES + 1,
            mime_type=ResumeMimeType.PDF.value,
        )
        session.add(oversized)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Master partial unique index blocks two active masters simultaneously.
        master_v1 = Resume(
            candidate_id=profile.id,
            version_label="Master v1",
            original_filename="resume_v1.pdf",
            file_path=f"resumes/{profile.id}/{uuid.uuid4()}.pdf",
            file_hash="b" * 64,
            file_size_bytes=123_456,
            mime_type=ResumeMimeType.PDF.value,
            is_master=True,
            parse_status=ResumeParseStatus.PARSED.value,
        )
        session.add(master_v1)
        session.commit()

        second_master = Resume(
            candidate_id=profile.id,
            version_label="Illegal Second Master",
            original_filename="resume_v2.pdf",
            file_path=f"resumes/{profile.id}/{uuid.uuid4()}.pdf",
            file_hash="c" * 64,
            file_size_bytes=200_000,
            mime_type=ResumeMimeType.PDF.value,
            is_master=True,
        )
        session.add(second_master)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Archiving v1 allows promoting v2 as active master cleanly.
        master_v1.archived_at = datetime.now(UTC)
        session.add(second_master)
        session.commit()

        # Link an extracted skill, achievement, and generated doc to second_master,
        # then delete second_master to verify ON DELETE SET NULL preserves records.
        skill = CandidateSkill(
            candidate_id=profile.id,
            skill_name="PostgreSQL",
            normalized_name="postgresql",
            origin=CandidateOrigin.RESUME_EXTRACTED.value,
            is_verified=False,
            source_resume_id=second_master.id,
        )
        ach = CandidateAchievement(
            candidate_id=profile.id,
            title="Dean List",
            origin=CandidateOrigin.RESUME_EXTRACTED.value,
            is_verified=False,
            source_resume_id=second_master.id,
        )
        gen_doc = GeneratedDocument(
            candidate_id=profile.id,
            source_resume_id=second_master.id,
            doc_type=GeneratedDocType.RESUME_PDF.value,
            title="Tailored Backend Resume",
            file_path=f"generated/{profile.id}/{uuid.uuid4()}.pdf",
            file_hash="d" * 64,
            file_size_bytes=55_000,
            mime_type=ResumeMimeType.PDF.value,
        )
        session.add_all([skill, ach, gen_doc])
        session.commit()

        skill_id, ach_id, doc_id = skill.id, ach.id, gen_doc.id
        session.delete(second_master)
        session.commit()
        session.expire_all()

        assert session.get(CandidateSkill, skill_id).source_resume_id is None  # type: ignore[union-attr]
        assert session.get(CandidateAchievement, ach_id).source_resume_id is None  # type: ignore[union-attr]
        assert session.get(GeneratedDocument, doc_id).source_resume_id is None  # type: ignore[union-attr]


@pytest.mark.integration
def test_initial_candidate_profile_seed_is_idempotent_and_unverified(
    phase1_test_engine,
) -> None:
    """Verify Medicaps 2023-2027 seed creates editable SYSTEM_SEEDED non-fabricated defaults."""
    with Session(phase1_test_engine) as session:
        seeded = seed_initial_candidate_profile(session)
        session.commit()

        assert seeded.full_name == "Harshit Soni"
        assert seeded.email is None
        assert seeded.phone is None
        assert seeded.current_city is None
        assert seeded.current_state is None
        assert seeded.origin == CandidateOrigin.SYSTEM_SEEDED.value
        assert seeded.is_verified is False
        assert seeded.verified_at is None
        assert seeded.preferences is not None
        assert seeded.preferences.origin == CandidateOrigin.SYSTEM_SEEDED.value
        assert seeded.preferences.is_verified is False
        assert seeded.preferences.preferred_start_from == date(2027, 1, 1)
        assert seeded.preferences.preferred_start_to == date(2027, 4, 30)
        assert len(seeded.educations) == 1
        edu = seeded.educations[0]
        assert edu.degree == "B.Tech Computer Science and Engineering"
        assert edu.institution == "Medicaps University"
        assert edu.batch_label == "2023-2027"
        assert edu.start_date is None
        assert edu.graduation_date is None
        assert edu.expected_graduation_month == 6
        assert edu.expected_graduation_year == 2027
        assert edu.cgpa is None
        assert edu.percentage is None
        assert edu.active_backlogs is None
        assert edu.origin == CandidateOrigin.SYSTEM_SEEDED.value
        assert edu.is_verified is False
        assert len(seeded.availabilities) == 2

        # Editing seeded profile and re-seeding must not overwrite user edits or duplicate rows.
        seeded.full_name = "Updated Candidate Name"
        session.commit()

        reseeded = seed_initial_candidate_profile(session)
        session.commit()
        assert reseeded.id == seeded.id
        assert reseeded.full_name == "Updated Candidate Name"
        assert len(reseeded.educations) == 1
        assert len(reseeded.availabilities) == 2



@pytest.mark.integration
def test_0003_downgrade_fails_closed_on_populated_nulls_without_data_loss(
    phase1_test_engine,
    test_settings: Settings,
) -> None:
    """Verify 0003 -> 0002 downgrade refuses populated NULL email/backlogs or June 2027 data."""
    db_url = _get_test_db_url(test_settings)
    cfg = _make_alembic_config(db_url)

    with Session(phase1_test_engine) as session:
        profile = CandidateProfile(
            full_name="Harshit Soni",
            email=None,
            current_city=None,
            current_state=None,
            origin=CandidateOrigin.SYSTEM_SEEDED.value,
            is_verified=False,
            verified_at=None,
        )
        session.add(profile)
        session.flush()

        education = CandidateEducation(
            candidate_id=profile.id,
            degree="B.Tech Computer Science and Engineering",
            institution="Medicaps University",
            batch_label="2023-2027",
            start_date=None,
            graduation_date=None,
            expected_graduation_month=6,
            expected_graduation_year=2027,
            active_backlogs=None,
            origin=CandidateOrigin.SYSTEM_SEEDED.value,
            is_verified=False,
            verified_at=None,
        )
        session.add(education)
        session.commit()
        profile_id = profile.id
        education_id = education.id

    with pytest.raises(RuntimeError) as exc_info:
        command.downgrade(cfg, "0002_candidate_and_resume_schema")

    message = str(exc_info.value)
    assert "Refusing non-lossless downgrade" in message
    assert "email IS NULL" in message
    assert "active_backlogs IS NULL" in message
    assert "expected_graduation_month/year" in message

    with phase1_test_engine.connect() as conn:
        version_num = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert version_num == "0003_candidate_seed_precision"

    with Session(phase1_test_engine) as verify_session:
        persisted_profile = verify_session.get(CandidateProfile, profile_id)
        persisted_edu = verify_session.get(CandidateEducation, education_id)
        assert persisted_profile is not None
        assert persisted_profile.email is None
        assert persisted_profile.is_verified is False
        assert persisted_edu is not None
        assert persisted_edu.active_backlogs is None
        assert persisted_edu.expected_graduation_month == 6
        assert persisted_edu.expected_graduation_year == 2027
        assert persisted_edu.is_verified is False

    command.check(cfg)


@pytest.mark.integration
def test_0003_downgrade_protects_expected_graduation_precision_when_email_and_backlogs_set(
    phase1_test_engine,
    test_settings: Settings,
) -> None:
    """Verify 0003 -> 0002 blocks silent drop of expected graduation precision."""
    db_url = _get_test_db_url(test_settings)
    cfg = _make_alembic_config(db_url)

    with Session(phase1_test_engine) as session:
        profile = CandidateProfile(
            full_name="Harshit Soni",
            email="verified.user@example.edu",
            origin=CandidateOrigin.USER_ENTERED.value,
            is_verified=False,
        )
        session.add(profile)
        session.flush()

        education = CandidateEducation(
            candidate_id=profile.id,
            degree="B.Tech Computer Science and Engineering",
            institution="Medicaps University",
            batch_label="2023-2027",
            expected_graduation_month=6,
            expected_graduation_year=2027,
            active_backlogs=1,
            origin=CandidateOrigin.USER_ENTERED.value,
            is_verified=False,
        )
        session.add(education)
        session.commit()
        education_id = education.id

    with pytest.raises(RuntimeError) as exc_info:
        command.downgrade(cfg, "0002_candidate_and_resume_schema")

    message = str(exc_info.value)
    assert "expected_graduation_month/year" in message
    assert "email IS NULL" not in message
    assert "active_backlogs IS NULL" not in message

    with Session(phase1_test_engine) as verify_session:
        persisted_edu = verify_session.get(CandidateEducation, education_id)
        assert persisted_edu is not None
        assert persisted_edu.expected_graduation_month == 6
        assert persisted_edu.expected_graduation_year == 2027
        assert persisted_edu.active_backlogs == 1

    # Clean explicit removal allows lossless 0003 -> 0002 -> 0003 round-trip.
    _truncate_phase1_tables(phase1_test_engine)
    command.downgrade(cfg, "0002_candidate_and_resume_schema")
    with phase1_test_engine.connect() as conn:
        version_after_down = conn.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
    assert version_after_down == "0002_candidate_and_resume_schema"

    command.upgrade(cfg, "head")
    command.check(cfg)
