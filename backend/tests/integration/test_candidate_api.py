"""Live PostgreSQL 18 integration tests for `/api/v1/candidate` CRUD, RBAC, and verification."""

from __future__ import annotations

import asyncio
import os
import sys
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from alembic import command
from app.core.config import Settings, extract_database_name, normalize_postgres_url
from app.core.security import create_session_token
from app.main import create_app
from app.modules.audit.models import AuditLog
from app.modules.candidate import router as candidate_router
from app.modules.candidate.models import (
    AchievementCategory,
    CandidateAchievement,
    CandidateOrigin,
    CandidateProfile,
    CandidateSkill,
)
from app.modules.resume.models import Resume, ResumeMimeType
from tests.conftest import assert_problem_detail


def _get_test_db_url(test_settings: Settings) -> str:
    raw = os.environ.get("TEST_DATABASE_URL", test_settings.test_database_url)
    normalized = normalize_postgres_url(raw)
    db_name = extract_database_name(normalized)
    if not db_name.endswith("_test"):
        pytest.fail(f"Unsafe test database name '{db_name}'; must end with '_test'.")
    return normalized


def _make_alembic_config(db_url: str) -> Config:
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _truncate_candidate_tables(db_url: str) -> None:
    engine = create_engine(db_url, connect_args={"connect_timeout": 3})
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE TABLE audit_logs, generated_documents, resume_job_mappings, "
                    "resume_analyses, resume_skills, resume_sections, candidate_achievements, "
                    "candidate_certifications, candidate_experience, candidate_education, "
                    "candidate_projects, candidate_skills, candidate_availability, "
                    "candidate_preferences, resumes, candidate_profiles CASCADE"
                )
            )
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def event_loop_policy() -> asyncio.AbstractEventLoopPolicy:
    """Use SelectorEventLoop on Windows so psycopg async pool works under pytest-asyncio."""
    if sys.platform == "win32":
        return asyncio.WindowsSelectorEventLoopPolicy()
    return asyncio.get_event_loop_policy()


@pytest.fixture
async def candidate_env(
    test_settings: Settings,
) -> AsyncIterator[tuple[httpx.AsyncClient, Settings, str]]:
    """Provide isolated PG 18 DB + FastAPI client with `/api/v1/candidate` registered."""
    db_url = _get_test_db_url(test_settings)
    cfg = _make_alembic_config(db_url)
    command.upgrade(cfg, "head")
    _truncate_candidate_tables(db_url)

    runtime_settings = test_settings.model_copy(
        update={"database_url": db_url, "test_database_url": db_url}
    )
    application = create_app(runtime_settings)
    application.include_router(candidate_router, prefix="/api/v1")

    transport = httpx.ASGITransport(app=application)
    try:
        async with (
            application.router.lifespan_context(application),
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as client,
        ):
            yield client, runtime_settings, db_url
    finally:
        _truncate_candidate_tables(db_url)


def _auth_headers(settings: Settings, *, request_id: str | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {settings.api_auth_token.get_secret_value()}"}
    if request_id:
        headers["X-Request-ID"] = request_id
    return headers


@pytest.mark.integration
@pytest.mark.asyncio
async def test_candidate_endpoints_enforce_auth_401_and_rbac_403(
    candidate_env: tuple[httpx.AsyncClient, Settings, str],
) -> None:
    client, settings, _ = candidate_env
    dummy_id = uuid.uuid4()

    for method, path in (
        ("GET", "/api/v1/candidate/profile"),
        ("PUT", "/api/v1/candidate/profile"),
        ("POST", "/api/v1/candidate/profile/verify"),
        ("GET", "/api/v1/candidate/preferences"),
        ("GET", "/api/v1/candidate/skills"),
        ("POST", "/api/v1/candidate/achievements"),
        ("PATCH", f"/api/v1/candidate/achievements/{dummy_id}"),
        ("DELETE", f"/api/v1/candidate/achievements/{dummy_id}"),
        ("POST", f"/api/v1/candidate/skills/{dummy_id}/verify"),
        ("POST", f"/api/v1/candidate/skills/{dummy_id}/unverify"),
    ):
        resp = await client.request(method, path)
        assert resp.status_code == 401
        assert resp.headers["www-authenticate"] == "Bearer"
        assert_problem_detail(resp.json(), expected_status=401, expected_slug="unauthorized")

    scheduler_token, _ = create_session_token(settings, actor="scheduler")
    wrong_actor_headers = {"Authorization": f"Bearer {scheduler_token}"}
    for method, path in (
        ("GET", "/api/v1/candidate/profile"),
        ("GET", "/api/v1/candidate/preferences"),
        ("GET", "/api/v1/candidate/skills"),
        ("POST", f"/api/v1/candidate/skills/{dummy_id}/verify"),
    ):
        resp = await client.request(method, path, headers=wrong_actor_headers)
        assert resp.status_code == 403
        assert_problem_detail(resp.json(), expected_status=403, expected_slug="forbidden")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_profile_idempotently_seeds_precision_faithful_baseline(
    candidate_env: tuple[httpx.AsyncClient, Settings, str],
) -> None:
    client, settings, _ = candidate_env
    headers = _auth_headers(settings)

    first = await client.get("/api/v1/candidate/profile", headers=headers)
    assert first.status_code == 200
    body = first.json()
    assert body["full_name"] == "Harshit Soni"
    assert body["email"] is None
    assert body["phone"] is None
    assert body["current_city"] is None
    assert body["current_state"] is None
    assert body["country"] == "India"
    assert body["origin"] == "SYSTEM_SEEDED"
    assert body["is_verified"] is False
    assert body["verified_at"] is None
    assert body["completeness_score"] == 0.0
    assert body["preferences"]["origin"] == "SYSTEM_SEEDED"
    assert body["preferences"]["is_verified"] is False
    assert body["preferences"]["preferred_start_from"] == "2027-01-01"
    assert body["preferences"]["preferred_start_to"] == "2027-04-30"
    assert body["section_counts"]["availability"] == {
        "total": 2,
        "verified": 0,
        "pending_verification": 2,
    }
    assert body["section_counts"]["education"] == {
        "total": 1,
        "verified": 0,
        "pending_verification": 1,
    }
    assert body["section_counts"]["achievements"] == {
        "total": 0,
        "verified": 0,
        "pending_verification": 0,
    }

    edu_resp = await client.get("/api/v1/candidate/education", headers=headers)
    assert edu_resp.status_code == 200
    edu = edu_resp.json()[0]
    assert edu["institution"] == "Medicaps University"
    assert edu["batch_label"] == "2023-2027"
    assert edu["start_date"] is None
    assert edu["graduation_date"] is None
    assert edu["expected_graduation_month"] == 6
    assert edu["expected_graduation_year"] == 2027
    assert edu["cgpa"] is None
    assert edu["percentage"] is None
    assert edu["active_backlogs"] is None
    assert edu["origin"] == "SYSTEM_SEEDED"
    assert edu["is_verified"] is False

    second = await client.get("/api/v1/candidate/profile", headers=headers)
    assert second.status_code == 200
    assert second.json()["id"] == body["id"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_profile_and_preferences_verify_unverify_edit_and_audit(
    candidate_env: tuple[httpx.AsyncClient, Settings, str],
) -> None:
    client, settings, db_url = candidate_env
    headers = _auth_headers(settings, request_id="req_profile_audit_01")

    await client.get("/api/v1/candidate/profile", headers=headers)

    # Verify seeded profile directly (origin remains SYSTEM_SEEDED)
    verify_resp = await client.post("/api/v1/candidate/profile/verify", headers=headers)
    assert verify_resp.status_code == 200
    v_data = verify_resp.json()
    assert v_data["origin"] == "SYSTEM_SEEDED"
    assert v_data["is_verified"] is True
    assert v_data["verified_at"] is not None

    # No-op PUT with identical fields keeps is_verified=True
    noop_put = await client.put(
        "/api/v1/candidate/profile",
        headers=headers,
        json={
            "full_name": "Harshit Soni",
            "country": "India",
            "headline": "B.Tech Computer Science and Engineering (2023–2027)",
        },
    )
    assert noop_put.status_code == 200
    assert noop_put.json()["is_verified"] is True
    assert noop_put.json()["origin"] == "SYSTEM_SEEDED"

    # Editing content fields resets verification and promotes SYSTEM_SEEDED -> USER_ENTERED
    updated = await client.put(
        "/api/v1/candidate/profile",
        headers=headers,
        json={
            "full_name": "Harshit Soni",
            "email": "harshit.real@example.edu",
            "phone": "+91-9876543210",
            "current_city": "Indore",
            "current_state": "Madhya Pradesh",
            "country": "India",
            "headline": "Backend & AI Engineer",
            "github_url": "https://github.com/harshitsoni",
            "linkedin_url": "https://linkedin.com/in/harshitsoni",
        },
    )
    assert updated.status_code == 200
    u_data = updated.json()
    assert u_data["origin"] == "USER_ENTERED"
    assert u_data["is_verified"] is False
    assert u_data["verified_at"] is None
    assert u_data["completeness_score"] == 0.0

    # Re-verify profile -> completeness increases to 20.0
    reverify = await client.post(
        "/api/v1/candidate/profile/verify",
        headers=headers,
        json={"is_verified": True},
    )
    assert reverify.status_code == 200
    assert reverify.json()["is_verified"] is True

    prof_after = await client.get("/api/v1/candidate/profile", headers=headers)
    assert prof_after.json()["completeness_score"] == 20.0

    # Preferences verify / unverify / edit
    pref_verify = await client.post("/api/v1/candidate/preferences/verify", headers=headers)
    assert pref_verify.status_code == 200
    assert pref_verify.json()["origin"] == "SYSTEM_SEEDED"
    assert pref_verify.json()["is_verified"] is True

    pref_edit = await client.put(
        "/api/v1/candidate/preferences",
        headers=headers,
        json={
            "target_roles": ["Backend Developer", "AI/ML Engineer"],
            "preferred_locations": ["Bengaluru", "Remote India"],
            "workplace_types": ["REMOTE", "HYBRID"],
            "preferred_employment_types": ["INTERNSHIP"],
            "ppo_priority": "REQUIRED",
            "min_stipend_inr": 25000,
        },
    )
    assert pref_edit.status_code == 200
    assert pref_edit.json()["origin"] == "USER_ENTERED"
    assert pref_edit.json()["is_verified"] is False

    pref_unverify = await client.post("/api/v1/candidate/preferences/unverify", headers=headers)
    assert pref_unverify.status_code == 200
    assert pref_unverify.json()["is_verified"] is False

    # Verify AuditLog recorded sanitized snapshots (no raw email/phone) and request_id
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            logs = list(
                session.scalars(
                    select(AuditLog).order_by(AuditLog.created_at.asc())
                ).all()
            )
            assert len(logs) >= 5
            update_log = next(log for log in logs if log.action == "candidate.profile.updated")
            assert update_log.actor == "candidate"
            assert update_log.request_id == "req_profile_audit_01"
            assert update_log.after_state is not None
            assert update_log.after_state["email"] == "[REDACTED]"
            assert update_log.after_state["phone"] == "[REDACTED]"
            assert "harshit.real@example.edu" not in str(update_log.after_state)
            assert "9876543210" not in str(update_log.after_state)
            assert update_log.after_state["origin"] == "USER_ENTERED"
    finally:
        engine.dispose()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_all_seven_sections_crud_dedup_and_provenance_verify(
    candidate_env: tuple[httpx.AsyncClient, Settings, str],
) -> None:
    client, settings, db_url = candidate_env
    headers = _auth_headers(settings)

    profile_resp = await client.get("/api/v1/candidate/profile", headers=headers)
    profile_id = uuid.UUID(profile_resp.json()["id"])

    # 1. Availability
    avail_create = await client.post(
        "/api/v1/candidate/availability",
        headers=headers,
        json={
            "window_type": "EXAM_BLACKOUT",
            "label": "8th Semester End-Sem Exams",
            "start_date": "2027-04-10",
            "end_date": "2027-04-20",
            "is_available": False,
            "exam_name": "RGPV/Medicaps 8th Sem",
        },
    )
    assert avail_create.status_code == 201
    avail_id = avail_create.json()["id"]
    assert avail_create.json()["origin"] == "USER_ENTERED"
    assert avail_create.json()["is_verified"] is False

    # Partial PATCH date range conflict -> 422
    bad_avail_patch = await client.patch(
        f"/api/v1/candidate/availability/{avail_id}",
        headers=headers,
        json={"end_date": "2027-04-01"},
    )
    assert bad_avail_patch.status_code == 422
    assert_problem_detail(bad_avail_patch.json(), expected_status=422)

    # 2. Skills + deduplication 409
    skill_create = await client.post(
        "/api/v1/candidate/skills",
        headers=headers,
        json={
            "skill_name": "FastAPI",
            "category": "FRAMEWORK",
            "proficiency": "ADVANCED",
            "is_primary": True,
        },
    )
    assert skill_create.status_code == 201
    skill_id = skill_create.json()["id"]
    assert skill_create.json()["normalized_name"] == "fastapi"

    dup_skill = await client.post(
        "/api/v1/candidate/skills",
        headers=headers,
        json={"skill_name": "  fastapi  "},
    )
    assert dup_skill.status_code == 409
    assert_problem_detail(dup_skill.json(), expected_status=409, expected_slug="conflict")

    # 3. Projects
    proj_create = await client.post(
        "/api/v1/candidate/projects",
        headers=headers,
        json={
            "title": "CareerPilot AI",
            "tech_stack": ["Python", "FastAPI", "PostgreSQL"],
            "description": "Local-first internship and job discovery copilot.",
            "repo_url": "https://github.com/harshitsoni/careerpilot",
        },
    )
    assert proj_create.status_code == 201
    proj_id = proj_create.json()["id"]

    # 4. Education (patch seeded education + verify)
    edu_list = (await client.get("/api/v1/candidate/education", headers=headers)).json()
    edu_id = edu_list[0]["id"]
    edu_patch = await client.patch(
        f"/api/v1/candidate/education/{edu_id}",
        headers=headers,
        json={"cgpa": 8.65, "active_backlogs": 0},
    )
    assert edu_patch.status_code == 200
    assert edu_patch.json()["origin"] == "USER_ENTERED"
    assert float(edu_patch.json()["cgpa"]) == pytest.approx(8.65)
    assert edu_patch.json()["active_backlogs"] == 0

    # 5. Experience
    exp_create = await client.post(
        "/api/v1/candidate/experience",
        headers=headers,
        json={
            "company_name": "Acme Software",
            "role_title": "Python Backend Intern",
            "employment_type": "INTERNSHIP",
            "workplace_type": "REMOTE",
            "start_date": "2026-05-01",
            "end_date": "2026-07-31",
            "highlights": ["Built async FastAPI endpoints"],
        },
    )
    assert exp_create.status_code == 201
    exp_id = exp_create.json()["id"]

    # 6. Certifications
    cert_create = await client.post(
        "/api/v1/candidate/certifications",
        headers=headers,
        json={
            "name": "AWS Certified Cloud Practitioner",
            "issuer": "Amazon Web Services",
            "credential_url": "https://aws.amazon.com/verification/123",
            "issued_date": "2026-01-15",
        },
    )
    assert cert_create.status_code == 201
    cert_id = cert_create.json()["id"]

    # 7. Achievements (normalized candidate_achievements per ADR-007)
    ach_create = await client.post(
        "/api/v1/candidate/achievements",
        headers=headers,
        json={
            "title": "Smart India Hackathon Finalist",
            "category": "HACKATHON",
            "issuer": "Ministry of Education",
            "achieved_date": "2025-12-10",
            "url": "https://sih.gov.in/results",
        },
    )
    assert ach_create.status_code == 201
    ach_id = ach_create.json()["id"]

    # Verify items via generic /{section}/{item_id}/verify & filter GET ?is_verified=true
    for section, item_id in (
        ("availability", avail_id),
        ("skills", skill_id),
        ("projects", proj_id),
        ("education", edu_id),
        ("experience", exp_id),
        ("certifications", cert_id),
        ("achievements", ach_id),
    ):
        v_resp = await client.post(
            f"/api/v1/candidate/{section}/{item_id}/verify",
            headers=headers,
        )
        assert v_resp.status_code == 200
        assert v_resp.json()["is_verified"] is True
        assert v_resp.json()["verified_at"] is not None

    verified_ach = await client.get(
        "/api/v1/candidate/achievements?is_verified=true",
        headers=headers,
    )
    assert verified_ach.status_code == 200
    assert len(verified_ach.json()) == 1

    # Editing verified achievement resets is_verified=False, verified_at=None
    ach_patch = await client.patch(
        f"/api/v1/candidate/achievements/{ach_id}",
        headers=headers,
        json={"description": "National finalist among 500+ teams"},
    )
    assert ach_patch.status_code == 200
    assert ach_patch.json()["is_verified"] is False
    assert ach_patch.json()["verified_at"] is None

    # Verify with {"is_verified": false} and /unverify
    toggle_false = await client.post(
        f"/api/v1/candidate/skills/{skill_id}/verify",
        headers=headers,
        json={"is_verified": False},
    )
    assert toggle_false.status_code == 200
    assert toggle_false.json()["is_verified"] is False
    assert toggle_false.json()["verified_at"] is None

    unverify_proj = await client.post(
        f"/api/v1/candidate/projects/{proj_id}/unverify",
        headers=headers,
    )
    assert unverify_proj.status_code == 200
    assert unverify_proj.json()["is_verified"] is False

    # Seed a RESUME_EXTRACTED achievement directly and verify provenance preservation
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            resume = Resume(
                candidate_id=profile_id,
                version_label="Resume v1",
                original_filename="resume.pdf",
                file_path=f"resumes/{profile_id}/{uuid.uuid4()}.pdf",
                file_hash="a" * 64,
                file_size_bytes=1024,
                mime_type=ResumeMimeType.PDF.value,
            )
            session.add(resume)
            session.flush()
            extracted_ach = CandidateAchievement(
                candidate_id=profile_id,
                title="ICPC Regionalist",
                category=AchievementCategory.COMPETITION.value,
                origin=CandidateOrigin.RESUME_EXTRACTED.value,
                is_verified=False,
                source_resume_id=resume.id,
            )
            session.add(extracted_ach)
            session.commit()
            extracted_id = extracted_ach.id
            resume_id = resume.id
    finally:
        engine.dispose()

    v_ext = await client.post(
        f"/api/v1/candidate/achievements/{extracted_id}/verify",
        headers=headers,
    )
    assert v_ext.status_code == 200
    assert v_ext.json()["origin"] == "RESUME_EXTRACTED"
    assert v_ext.json()["is_verified"] is True

    # Editing RESUME_EXTRACTED verified record keeps origin & source_resume_id, resets verification
    p_ext = await client.patch(
        f"/api/v1/candidate/achievements/{extracted_id}",
        headers=headers,
        json={"issuer": "ICPC Foundation"},
    )
    assert p_ext.status_code == 200
    assert p_ext.json()["origin"] == "RESUME_EXTRACTED"
    assert p_ext.json()["source_resume_id"] == str(resume_id)
    assert p_ext.json()["is_verified"] is False

    # Delete achievement -> 204, subsequent GET/DELETE -> empty / 404
    del_resp = await client.delete(
        f"/api/v1/candidate/achievements/{extracted_id}",
        headers=headers,
    )
    assert del_resp.status_code == 204
    missing_del = await client.delete(
        f"/api/v1/candidate/achievements/{extracted_id}",
        headers=headers,
    )
    assert missing_del.status_code == 404
    assert_problem_detail(missing_del.json(), expected_status=404, expected_slug="not-found")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_validation_422_and_cross_profile_ownership_isolation_404(
    candidate_env: tuple[httpx.AsyncClient, Settings, str],
) -> None:
    client, settings, db_url = candidate_env
    headers = _auth_headers(settings)

    await client.get("/api/v1/candidate/profile", headers=headers)

    # Create an inactive profile with an item to test strict active-profile scoping
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            other = CandidateProfile(
                full_name="Other Inactive Candidate",
                email="other@example.edu",
                is_active=False,
                origin=CandidateOrigin.USER_ENTERED.value,
            )
            session.add(other)
            session.flush()
            other_skill = CandidateSkill(
                candidate_id=other.id,
                skill_name="Rust",
                normalized_name="rust",
                origin=CandidateOrigin.USER_ENTERED.value,
                is_verified=False,
            )
            session.add(other_skill)
            session.commit()
            other_skill_id = other_skill.id
    finally:
        engine.dispose()

    # Active candidate cannot see, patch, verify, or delete inactive profile's skill
    skills_list = (await client.get("/api/v1/candidate/skills", headers=headers)).json()
    assert all(s["id"] != str(other_skill_id) for s in skills_list)

    for method, path, body in (
        ("PATCH", f"/api/v1/candidate/skills/{other_skill_id}", {"proficiency": "EXPERT"}),
        ("POST", f"/api/v1/candidate/skills/{other_skill_id}/verify", None),
        ("POST", f"/api/v1/candidate/skills/{other_skill_id}/unverify", None),
        ("DELETE", f"/api/v1/candidate/skills/{other_skill_id}", None),
    ):
        resp = await client.request(method, path, headers=headers, json=body)
        assert resp.status_code == 404
        assert_problem_detail(resp.json(), expected_status=404, expected_slug="not-found")

    # Verify other_skill remains untouched in DB
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            untouched = session.get(CandidateSkill, other_skill_id)
            assert untouched is not None
            assert untouched.is_verified is False
            assert untouched.proficiency == "INTERMEDIATE"
    finally:
        engine.dispose()

    # Invalid section name -> 422 RFC 7807
    bad_sec = await client.post(
        f"/api/v1/candidate/nonexistent/{uuid.uuid4()}/verify",
        headers=headers,
    )
    assert bad_sec.status_code == 422
    assert_problem_detail(bad_sec.json(), expected_status=422, expected_slug="validation-error")

    # Unsafe URL -> 422 RFC 7807
    bad_url = await client.put(
        "/api/v1/candidate/profile",
        headers=headers,
        json={"full_name": "Harshit Soni", "github_url": "javascript:alert(1)"},
    )
    assert bad_url.status_code == 422
    assert_problem_detail(bad_url.json(), expected_status=422, expected_slug="validation-error")

    # Extra forbidden field -> 422 RFC 7807
    extra_field = await client.post(
        "/api/v1/candidate/skills",
        headers=headers,
        json={"skill_name": "Go", "is_verified": True},
    )
    assert extra_field.status_code == 422
    assert_problem_detail(extra_field.json(), expected_status=422, expected_slug="validation-error")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_cookie_auth_works_for_candidate_routes(
    candidate_env: tuple[httpx.AsyncClient, Settings, str],
) -> None:
    client, _, _ = candidate_env
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"passphrase": "test-passphrase-value", "issue_cookie": True},
    )
    assert login_resp.status_code == 200
    assert "cp_session" in client.cookies

    prof_resp = await client.get("/api/v1/candidate/profile")
    assert prof_resp.status_code == 200
    assert prof_resp.json()["full_name"] == "Harshit Soni"
