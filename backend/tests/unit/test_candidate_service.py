"""Unit tests for Candidate DTO validation, provenance rules, scoring, and audit sanitization."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from app.modules.candidate.models import (
    AchievementCategory,
    AvailabilityWindowType,
    CandidateAvailability,
    CandidateCertification,
    CandidateEducation,
    CandidateExperience,
    CandidateOrigin,
    CandidatePreference,
    CandidateProfile,
    CandidateProject,
    CandidateSkill,
)
from app.modules.candidate.schemas import (
    CandidateAchievementCreateRequest,
    CandidateAchievementUpdateRequest,
    CandidateAvailabilityCreateRequest,
    CandidateCertificationCreateRequest,
    CandidateEducationCreateRequest,
    CandidateEducationUpdateRequest,
    CandidateExperienceCreateRequest,
    CandidatePreferencesUpsertRequest,
    CandidateProfileUpsertRequest,
    CandidateProjectCreateRequest,
    CandidateSkillCreateRequest,
    CandidateSkillUpdateRequest,
    VerifyRequest,
    normalize_skill_name,
)
from app.modules.candidate.service import (
    PROFILE_EDITABLE_FIELDS,
    PROFILE_PII_FIELDS,
    apply_content_mutation,
    apply_verification_state,
    can_stage_import_overwrite,
    compute_completeness_score,
    compute_section_counts,
    sanitize_audit_snapshot,
)


def _make_profile(*, is_verified: bool = False) -> CandidateProfile:
    now = datetime.now(UTC)
    profile = CandidateProfile(
        id=uuid.uuid4(),
        full_name="Harshit Soni",
        email=None,
        phone=None,
        current_city=None,
        current_state=None,
        country="India",
        headline="B.Tech CSE (2023-2027)",
        origin=CandidateOrigin.SYSTEM_SEEDED.value,
        is_verified=is_verified,
        verified_at=now if is_verified else None,
        is_active=True,
    )
    profile.preferences = CandidatePreference(
        id=uuid.uuid4(),
        candidate_id=profile.id,
        target_roles=["Backend Developer"],
        preferred_locations=["Bengaluru", "Remote India"],
        workplace_types=["REMOTE", "HYBRID"],
        preferred_employment_types=["INTERNSHIP", "FRESHER"],
        ppo_priority="HIGH",
        origin=CandidateOrigin.SYSTEM_SEEDED.value,
        is_verified=False,
        verified_at=None,
    )
    profile.availabilities = [
        CandidateAvailability(
            id=uuid.uuid4(),
            candidate_id=profile.id,
            window_type=AvailabilityWindowType.INTERNSHIP_WINDOW.value,
            label="Jan-Apr 2027",
            start_date=date(2027, 1, 1),
            end_date=date(2027, 4, 30),
            is_available=True,
            origin=CandidateOrigin.SYSTEM_SEEDED.value,
            is_verified=False,
            verified_at=None,
        )
    ]
    profile.educations = [
        CandidateEducation(
            id=uuid.uuid4(),
            candidate_id=profile.id,
            degree="B.Tech Computer Science and Engineering",
            institution="Medicaps University",
            batch_label="2023-2027",
            expected_graduation_month=6,
            expected_graduation_year=2027,
            is_current=True,
            active_backlogs=None,
            origin=CandidateOrigin.SYSTEM_SEEDED.value,
            is_verified=False,
            verified_at=None,
        )
    ]
    profile.skills = []
    profile.projects = []
    profile.experiences = []
    profile.certifications = []
    profile.achievements = []
    return profile


def test_normalize_skill_name() -> None:
    assert normalize_skill_name("  FastAPI  ") == "fastapi"
    assert normalize_skill_name("PostgreSQL   18") == "postgresql 18"
    assert normalize_skill_name("Node.js") == "node.js"


@pytest.mark.parametrize(
    ("schema_cls", "base_payload"),
    [
        (CandidateProfileUpsertRequest, {"full_name": "Harshit Soni"}),
        (CandidatePreferencesUpsertRequest, {}),
        (
            CandidateAvailabilityCreateRequest,
            {
                "window_type": "EXAM_BLACKOUT",
                "label": "8th Sem Exams",
                "start_date": "2027-04-10",
            },
        ),
        (CandidateSkillCreateRequest, {"skill_name": "Python"}),
        (CandidateProjectCreateRequest, {"title": "CareerPilot", "description": "Job tracker"}),
        (
            CandidateEducationCreateRequest,
            {"degree": "B.Tech CSE", "institution": "Medicaps University"},
        ),
        (
            CandidateExperienceCreateRequest,
            {"company_name": "Acme", "role_title": "Intern", "start_date": "2026-05-01"},
        ),
        (CandidateCertificationCreateRequest, {"name": "AWS SAA", "issuer": "Amazon"}),
        (CandidateAchievementCreateRequest, {"title": "SIH Finalist"}),
    ],
)
@pytest.mark.parametrize(
    "forbidden_field",
    [
        {"is_verified": True},
        {"verified_at": "2026-12-01T00:00:00Z"},
        {"origin": "SYSTEM_SEEDED"},
        {"source_resume_id": str(uuid.uuid4())},
        {"unexpected_extra": "bad"},
    ],
)
def test_request_schemas_forbid_provenance_and_extra_fields(
    schema_cls: type[Any],
    base_payload: dict[str, Any],
    forbidden_field: dict[str, Any],
) -> None:
    with pytest.raises(ValidationError):
        schema_cls(**base_payload, **forbidden_field)


def test_verify_request_forbids_extra_fields() -> None:
    assert VerifyRequest().is_verified is True
    assert VerifyRequest(is_verified=False).is_verified is False
    with pytest.raises(ValidationError):
        VerifyRequest(is_verified=True, origin="USER_ENTERED")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    "bad_url",
    [
        "javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "file:///C:/Windows/win.ini",
        "ftp://example.com/file",
        "   ",
        "https://example.com/has space",
    ],
)
def test_url_fields_reject_unsafe_schemes(bad_url: str) -> None:
    for field in ("github_url", "portfolio_url", "linkedin_url"):
        with pytest.raises(ValidationError):
            CandidateProfileUpsertRequest(full_name="Harshit", **{field: bad_url})

    for field in ("repo_url", "live_url"):
        with pytest.raises(ValidationError):
            CandidateProjectCreateRequest(
                title="Proj",
                description="Desc",
                **{field: bad_url},
            )

    with pytest.raises(ValidationError):
        CandidateCertificationCreateRequest(
            name="Cert",
            issuer="Issuer",
            credential_url=bad_url,
        )

    with pytest.raises(ValidationError):
        CandidateAchievementCreateRequest(
            title="Award",
            url=bad_url,
        )


def test_date_window_and_academic_precision_validations() -> None:
    with pytest.raises(ValidationError):
        CandidatePreferencesUpsertRequest(
            preferred_start_from=date(2027, 4, 30),
            preferred_start_to=date(2027, 1, 1),
        )

    with pytest.raises(ValidationError):
        CandidateAvailabilityCreateRequest(
            window_type=AvailabilityWindowType.EXAM_BLACKOUT,
            label="Exams",
            start_date=date(2027, 4, 20),
            end_date=date(2027, 4, 10),
        )

    with pytest.raises(ValidationError):
        CandidateProjectCreateRequest(
            title="Proj",
            description="Desc",
            start_date=date(2026, 6, 1),
            end_date=date(2026, 5, 1),
        )

    with pytest.raises(ValidationError):
        CandidateExperienceCreateRequest(
            company_name="Acme",
            role_title="Intern",
            start_date=date(2026, 6, 1),
            end_date=date(2026, 5, 1),
        )

    with pytest.raises(ValidationError):
        CandidateCertificationCreateRequest(
            name="Cert",
            issuer="Org",
            issued_date=date(2026, 6, 1),
            expires_date=date(2026, 5, 1),
        )

    with pytest.raises(ValidationError):
        CandidateEducationCreateRequest(
            degree="B.Tech",
            institution="Medicaps",
            start_date=date(2027, 6, 1),
            graduation_date=date(2023, 8, 1),
        )

    for bad_edu in (
        {"expected_graduation_month": 13},
        {"expected_graduation_month": 0},
        {"expected_graduation_year": 1900},
        {"cgpa": Decimal("10.5")},
        {"percentage": Decimal("101.0")},
        {"active_backlogs": -1},
    ):
        with pytest.raises(ValidationError):
            CandidateEducationCreateRequest(
                degree="B.Tech",
                institution="Medicaps",
                **bad_edu,  # type: ignore[arg-type]
            )

    edu_unknown = CandidateEducationCreateRequest(
        degree="B.Tech CSE",
        institution="Medicaps University",
        expected_graduation_month=6,
        expected_graduation_year=2027,
    )
    assert edu_unknown.active_backlogs is None
    assert edu_unknown.cgpa is None
    assert edu_unknown.start_date is None


def test_patch_schemas_reject_null_on_required_fields_but_allow_clearing_nullable() -> None:
    with pytest.raises(ValidationError):
        CandidateSkillUpdateRequest(skill_name=None)
    with pytest.raises(ValidationError):
        CandidateEducationUpdateRequest(degree=None)
    with pytest.raises(ValidationError):
        CandidateAchievementUpdateRequest(category=None)

    cleared = CandidateEducationUpdateRequest(cgpa=None, active_backlogs=None)
    dumped = cleared.model_dump(exclude_unset=True)
    assert dumped == {"cgpa": None, "active_backlogs": None}


def test_apply_content_mutation_provenance_and_verification_reset() -> None:
    now = datetime.now(UTC)
    resume_id = uuid.uuid4()

    # 1. SYSTEM_SEEDED verified record edited -> resets verification and promotes to USER_ENTERED
    seeded = SimpleNamespace(
        full_name="Harshit Soni",
        current_city=None,
        origin=CandidateOrigin.SYSTEM_SEEDED.value,
        is_verified=True,
        verified_at=now,
    )
    changed = apply_content_mutation(
        seeded,
        {"full_name": "Harshit Soni", "current_city": "Indore"},
        editable_fields=("full_name", "current_city"),
    )
    assert changed is True
    assert seeded.current_city == "Indore"
    assert seeded.is_verified is False
    assert seeded.verified_at is None
    assert seeded.origin == CandidateOrigin.USER_ENTERED.value

    # 2. RESUME_EXTRACTED verified edit resets verification, keeps origin & source_resume_id
    extracted = SimpleNamespace(
        title="Old Title",
        origin=CandidateOrigin.RESUME_EXTRACTED.value,
        is_verified=True,
        verified_at=now,
        source_resume_id=resume_id,
    )
    changed_extracted = apply_content_mutation(
        extracted,
        {"title": "Refined Title"},
        editable_fields=("title",),
    )
    assert changed_extracted is True
    assert extracted.is_verified is False
    assert extracted.verified_at is None
    assert extracted.origin == CandidateOrigin.RESUME_EXTRACTED.value
    assert extracted.source_resume_id == resume_id

    # 3. No-op update on verified record preserves verification
    verified_user = SimpleNamespace(
        title="Same Title",
        origin=CandidateOrigin.USER_ENTERED.value,
        is_verified=True,
        verified_at=now,
    )
    noop = apply_content_mutation(
        verified_user,
        {"title": "Same Title"},
        editable_fields=("title",),
    )
    assert noop is False
    assert verified_user.is_verified is True
    assert verified_user.verified_at == now


def test_apply_verification_state_and_non_overwrite_helper() -> None:
    resume_id = uuid.uuid4()
    record = SimpleNamespace(
        origin=CandidateOrigin.AI_SUGGESTED.value,
        is_verified=False,
        verified_at=None,
        source_resume_id=resume_id,
    )
    apply_verification_state(record, is_verified=True)
    assert record.is_verified is True
    assert record.verified_at is not None
    assert record.origin == CandidateOrigin.AI_SUGGESTED.value
    assert record.source_resume_id == resume_id

    # Verified records must never be overwritten during resume import
    assert can_stage_import_overwrite(record, overwrite_unverified=True) is False
    assert can_stage_import_overwrite(record, overwrite_unverified=False) is False

    apply_verification_state(record, is_verified=False)
    assert record.is_verified is False
    assert record.verified_at is None
    assert record.origin == CandidateOrigin.AI_SUGGESTED.value
    assert can_stage_import_overwrite(record, overwrite_unverified=True) is True
    assert can_stage_import_overwrite(record, overwrite_unverified=False) is False
    assert can_stage_import_overwrite(None, overwrite_unverified=False) is True


def test_completeness_score_counts_strictly_verified_records() -> None:
    profile = _make_profile(is_verified=False)
    # Unverified seeded records score 0.0
    assert compute_completeness_score(profile) == 0.0
    counts = compute_section_counts(profile)
    assert counts.availability.total == 1
    assert counts.availability.verified == 0
    assert counts.availability.pending_verification == 1
    assert counts.education.total == 1
    assert counts.education.pending_verification == 1
    assert counts.achievements.total == 0

    # Adding unverified skills/projects/achievements must NOT increase completeness
    profile.skills.append(
        CandidateSkill(
            id=uuid.uuid4(),
            candidate_id=profile.id,
            skill_name="Python",
            normalized_name="python",
            is_verified=False,
        )
    )
    assert compute_completeness_score(profile) == 0.0

    # Verify everything up to 100.0
    now = datetime.now(UTC)
    profile.email = "harshit@example.com"
    profile.current_city = "Indore"
    profile.github_url = "https://github.com/harshit"
    apply_verification_state(profile, is_verified=True, verified_at=now)
    apply_verification_state(profile.preferences, is_verified=True, verified_at=now)
    apply_verification_state(profile.availabilities[0], is_verified=True, verified_at=now)
    apply_verification_state(profile.educations[0], is_verified=True, verified_at=now)

    for idx, name in enumerate(("Python", "FastAPI", "PostgreSQL", "Docker", "SQLAlchemy")):
        profile.skills.append(
            CandidateSkill(
                id=uuid.uuid4(),
                candidate_id=profile.id,
                skill_name=name,
                normalized_name=f"{name.lower()}-{idx}",
                is_verified=True,
                verified_at=now,
            )
        )
    for title in ("CareerPilot", "ResumeEngine"):
        profile.projects.append(
            CandidateProject(
                id=uuid.uuid4(),
                candidate_id=profile.id,
                title=title,
                description="Built system",
                is_verified=True,
                verified_at=now,
            )
        )
    profile.experiences.append(
        CandidateExperience(
            id=uuid.uuid4(),
            candidate_id=profile.id,
            company_name="Acme",
            role_title="Backend Intern",
            start_date=date(2026, 5, 1),
            is_verified=True,
            verified_at=now,
        )
    )
    profile.certifications.append(
        CandidateCertification(
            id=uuid.uuid4(),
            candidate_id=profile.id,
            name="AWS",
            issuer="Amazon",
            is_verified=True,
            verified_at=now,
        )
    )
    from app.modules.candidate.models import CandidateAchievement

    profile.achievements.append(
        CandidateAchievement(
            id=uuid.uuid4(),
            candidate_id=profile.id,
            title="Hackathon Winner",
            category=AchievementCategory.HACKATHON.value,
            is_verified=True,
            verified_at=now,
        )
    )
    assert compute_completeness_score(profile) == 100.0


def test_sanitize_audit_snapshot_masks_pii_and_preserves_provenance() -> None:
    resume_id = uuid.uuid4()
    now = datetime.now(UTC)
    profile = _make_profile(is_verified=True)
    profile.email = "secret.candidate@example.edu"
    profile.phone = "+91-9999999999"
    profile.verified_at = now

    snapshot = sanitize_audit_snapshot(
        profile,
        fields=PROFILE_EDITABLE_FIELDS,
        pii_fields=PROFILE_PII_FIELDS,
    )
    assert snapshot["email"] == "[REDACTED]"
    assert snapshot["phone"] == "[REDACTED]"
    assert snapshot["full_name"] == "Harshit Soni"
    assert snapshot["origin"] == CandidateOrigin.SYSTEM_SEEDED.value
    assert snapshot["is_verified"] is True
    assert snapshot["verified_at"] == now.isoformat()

    skill = SimpleNamespace(
        skill_name="FastAPI",
        normalized_name="fastapi",
        category="FRAMEWORK",
        proficiency="ADVANCED",
        years_experience=Decimal("1.5"),
        is_primary=True,
        origin=CandidateOrigin.RESUME_EXTRACTED.value,
        is_verified=False,
        verified_at=None,
        source_resume_id=resume_id,
    )
    skill_snapshot = sanitize_audit_snapshot(
        skill,
        fields=("skill_name", "normalized_name", "years_experience"),
    )
    assert skill_snapshot["years_experience"] == 1.5
    assert skill_snapshot["source_resume_id"] == str(resume_id)
    assert skill_snapshot["origin"] == CandidateOrigin.RESUME_EXTRACTED.value
