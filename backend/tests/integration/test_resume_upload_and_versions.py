"""Live PostgreSQL 18 integration tests for `/api/v1/resumes` ingestion, security, and lifecycle."""

from __future__ import annotations

import asyncio
import hashlib
import io
import logging
import os
import sys
import uuid
import zipfile
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import docx
import httpx
import pytest
from alembic.config import Config
from pypdf import PdfWriter
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from alembic import command
from app.core.config import Settings, extract_database_name, normalize_postgres_url
from app.core.security import create_session_token
from app.main import create_app
from app.modules.audit.models import AuditLog
from app.modules.candidate.models import (
    CandidateEducation,
    CandidateOrigin,
    CandidateProfile,
    CandidateSkill,
)
from app.modules.resume import resume_router
from app.modules.resume.models import (
    MAX_RESUME_FILE_SIZE_BYTES,
    GeneratedDocType,
    GeneratedDocument,
    Resume,
    ResumeMimeType,
    ResumeSection,
)
from tests.conftest import assert_problem_detail

pytestmark = pytest.mark.integration


def _backend_dir() -> Path:
    return Path(__file__).resolve().parents[2]


def _get_test_db_url(settings: Settings) -> str:
    raw = os.environ.get("TEST_DATABASE_URL", settings.test_database_url)
    normalized = normalize_postgres_url(raw)
    db_name = extract_database_name(normalized)
    if not db_name.endswith("_test"):
        pytest.fail(f"Unsafe test database name '{db_name}'; must end with '_test'.")
    return normalized


def _make_sync_engine(db_url: str) -> Engine:
    return create_engine(db_url, connect_args={"connect_timeout": 3})


def _clean_database(engine: Engine) -> None:
    with Session(engine) as session:
        session.execute(delete(AuditLog))
        session.execute(delete(GeneratedDocument))
        session.execute(delete(ResumeSection))
        session.execute(delete(Resume))
        session.execute(delete(CandidateProfile))
        session.commit()


def _make_pdf_bytes(lines: list[str]) -> bytes:
    escaped = [
        line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines
    ]
    ops = ["BT", "/F1 11 Tf", "50 750 Td"]
    for idx, line in enumerate(escaped):
        if idx > 0:
            ops.append("0 -14 Td")
        ops.append(f"({line}) Tj")
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream\nendobj\n"
        ),
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = []
    for obj in objs:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        buf.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
        .encode("ascii")
    )
    return buf.getvalue()


def _make_docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = docx.Document()
    for para in paragraphs:
        doc.add_paragraph(para)
    if table_rows:
        cols = max(len(row) for row in table_rows)
        table = doc.add_table(rows=len(table_rows), cols=cols)
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                table.cell(r_idx, c_idx).text = val
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _auth_headers(settings: Settings) -> dict[str, str]:
    return {"Authorization": f"Bearer {settings.api_auth_token.get_secret_value()}"}


@pytest.fixture(scope="session")
def event_loop_policy() -> asyncio.AbstractEventLoopPolicy:
    """Use SelectorEventLoop on Windows so psycopg async pool works under pytest-asyncio."""
    if sys.platform == "win32":
        return asyncio.WindowsSelectorEventLoopPolicy()
    return asyncio.get_event_loop_policy()


@pytest.fixture(scope="module")
def migrated_db_url() -> str:
    raw = os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://careerpilot:careerpilot_dev_password@localhost:5433/careerpilot_test",
    )
    db_url = normalize_postgres_url(raw)
    db_name = extract_database_name(db_url)
    if not db_name.endswith("_test"):
        pytest.fail(f"Unsafe test database name '{db_name}'; must end with '_test'.")
    backend_dir = _backend_dir()
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")
    return db_url


@pytest.fixture
def db_engine(migrated_db_url: str) -> Iterator[Engine]:
    engine = _make_sync_engine(migrated_db_url)
    _clean_database(engine)
    try:
        yield engine
    finally:
        _clean_database(engine)
        engine.dispose()


@pytest.fixture
async def resume_client(
    test_settings: Settings,
    migrated_db_url: str,
    db_engine: Engine,
) -> AsyncIterator[httpx.AsyncClient]:
    """Build test ASGI client mounting `resume_router` without editing `app/main.py`."""
    _ = db_engine
    scoped_settings = test_settings.model_copy(
        update={
            "database_url": migrated_db_url,
            "test_database_url": migrated_db_url,
        }
    )
    application = create_app(scoped_settings)
    application.include_router(resume_router, prefix="/api/v1")
    transport = httpx.ASGITransport(app=application)
    async with (
        application.router.lifespan_context(application),
        httpx.AsyncClient(transport=transport, base_url="http://testserver") as client,
    ):
        yield client


@pytest.mark.asyncio
async def test_resume_endpoints_enforce_auth_and_candidate_actor_rbac(
    resume_client: httpx.AsyncClient,
    test_settings: Settings,
) -> None:
    fake_id = uuid.uuid4()
    pdf_bytes = _make_pdf_bytes(["Summary", "Backend Developer"])

    # Unauthenticated -> 401
    unauth_calls = [
        await resume_client.get("/api/v1/resumes"),
        await resume_client.get(f"/api/v1/resumes/{fake_id}"),
        await resume_client.post(
            "/api/v1/resumes/upload",
            files={"file": ("cv.pdf", pdf_bytes, ResumeMimeType.PDF.value)},
        ),
        await resume_client.post(
            f"/api/v1/resumes/{fake_id}/set-master",
            json={"confirm_master_designation": True},
        ),
        await resume_client.post(f"/api/v1/resumes/{fake_id}/archive"),
        await resume_client.delete(f"/api/v1/resumes/{fake_id}"),
        await resume_client.get(f"/api/v1/resumes/{fake_id}/download"),
    ]
    for resp in unauth_calls:
        assert resp.status_code == 401
        assert_problem_detail(resp.json(), expected_status=401, expected_slug="unauthorized")

    # Authenticated non-candidate actor -> 403
    non_candidate_token, _ = create_session_token(test_settings, actor="scheduler")
    forbidden_headers = {"Authorization": f"Bearer {non_candidate_token}"}
    for resp in [
        await resume_client.get("/api/v1/resumes", headers=forbidden_headers),
        await resume_client.post(
            "/api/v1/resumes/upload",
            headers=forbidden_headers,
            files={"file": ("cv.pdf", pdf_bytes, ResumeMimeType.PDF.value)},
        ),
    ]:
        assert resp.status_code == 403
        assert_problem_detail(resp.json(), expected_status=403, expected_slug="forbidden")


@pytest.mark.asyncio
async def test_upload_pdf_and_docx_provenance_no_pii_logs_and_no_auto_master(
    resume_client: httpx.AsyncClient,
    test_settings: Settings,
    db_engine: Engine,
    caplog: pytest.LogCaptureFixture,
) -> None:
    headers = _auth_headers(test_settings)
    secret_pii_text = "ConfidentialCandidatePII phone 9999988888 email pii@example.invalid"
    pdf_bytes = _make_pdf_bytes(
        [
            "Harshit Soni",
            secret_pii_text,
            "Education",
            "B.Tech CSE Medicaps University 2023-2027",
            "Skills",
            "Python FastAPI PostgreSQL",
            "Projects",
            "CareerPilot AI Backend",
        ]
    )

    app_logger = logging.getLogger("careerpilot")
    app_logger.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.INFO, logger="careerpilot"):
            upload_resp = await resume_client.post(
                "/api/v1/resumes/upload",
                headers=headers,
                files={"file": ("../../Harshit_Soni_CV.pdf", pdf_bytes, ResumeMimeType.PDF.value)},
                data={"version_label": "Master Candidate Draft", "set_as_master": "true"},
            )
    finally:
        app_logger.removeHandler(caplog.handler)

    assert upload_resp.status_code == 201
    data = upload_resp.json()
    assert data["is_master"] is False
    assert data["original_filename"] == "Harshit_Soni_CV.pdf"
    assert data["version_label"] == "Master Candidate Draft"
    assert data["file_hash"] == hashlib.sha256(pdf_bytes).hexdigest()
    assert data["file_size_bytes"] == len(pdf_bytes)
    assert data["mime_type"] == ResumeMimeType.PDF.value
    assert data["parse_status"] == "PARSED"
    assert data["parsed_at"] is not None
    assert "file_path" not in data
    assert data["parsed_payload"] == {
        "extractor": "deterministic_baseline",
        "origin": "RESUME_EXTRACTED",
        "requires_verification": True,
        "section_count": len(data["sections"]),
        "verified": False,
    }
    assert data["skills"] == []
    section_types = [sec["section_type"] for sec in data["sections"]]
    assert section_types == ["OTHER", "EDUCATION", "SKILLS", "PROJECTS"]

    # Zero PII or raw document text in Python logs
    assert secret_pii_text not in caplog.text
    assert "Harshit_Soni_CV.pdf" not in caplog.text
    assert "Medicaps University" not in caplog.text

    # Verify DB state: auto-seeded candidate untouched/unverified, file in STORAGE_ROOT, safe audit
    with Session(db_engine) as session:
        profile = session.scalar(
            select(CandidateProfile).where(CandidateProfile.is_active.is_(True))
        )
        assert profile is not None
        assert profile.origin == CandidateOrigin.SYSTEM_SEEDED.value
        assert profile.is_verified is False

        # Never creates or overwrites candidate_skills or verified qualifications
        assert session.scalars(select(CandidateSkill)).all() == []
        edu = session.scalar(select(CandidateEducation))
        assert edu is not None and edu.is_verified is False

        resume_row = session.get(Resume, uuid.UUID(data["id"]))
        assert resume_row is not None
        assert resume_row.file_path.startswith(f"resumes/{profile.id}/")
        stored_file = (test_settings.storage_root / resume_row.file_path).resolve()
        assert stored_file.is_file()
        assert stored_file.read_bytes() == pdf_bytes

        audit = session.scalar(
            select(AuditLog).where(
                AuditLog.entity_id == resume_row.id,
                AuditLog.action == "resume.uploaded",
            )
        )
        assert audit is not None
        assert set(audit.after_state.keys()) == {
            "resume_id",
            "version_label",
            "file_hash",
            "file_size_bytes",
            "mime_type",
            "is_master",
            "parse_status",
            "file_purged_at",
        }
        assert secret_pii_text not in str(audit.after_state)

    # Also upload a valid DOCX with paragraphs + tables
    docx_bytes = _make_docx_bytes(
        paragraphs=["Summary", "Python Backend Engineer", "Experience", "Intern at Acme"],
        table_rows=[["Skills", "FastAPI, SQLAlchemy"]],
    )
    docx_resp = await resume_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("backend_cv.docx", docx_bytes, ResumeMimeType.DOCX.value)},
    )
    assert docx_resp.status_code == 201
    docx_data = docx_resp.json()
    assert docx_data["is_master"] is False
    assert docx_data["version_label"] == "backend_cv"
    assert "FastAPI, SQLAlchemy" in (docx_data["parsed_text"] or "")


@pytest.mark.asyncio
async def test_upload_rejects_oversized_empty_spoofed_encrypted_and_zip_bomb_files(
    resume_client: httpx.AsyncClient,
    test_settings: Settings,
    db_engine: Engine,
) -> None:
    headers = _auth_headers(test_settings)

    # > 10 MiB payload -> 413
    too_large = b"%PDF-1.4\n" + b"0" * (MAX_RESUME_FILE_SIZE_BYTES + 10)
    resp_413 = await resume_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("huge.pdf", too_large, ResumeMimeType.PDF.value)},
    )
    assert resp_413.status_code == 413
    assert_problem_detail(resp_413.json(), expected_status=413, expected_slug="payload-too-large")

    # 0-byte -> 422
    resp_empty = await resume_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("empty.pdf", b"", ResumeMimeType.PDF.value)},
    )
    assert resp_empty.status_code == 422

    # Spoofed PDF bytes -> 422
    resp_spoof = await resume_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("spoof.pdf", b"not-a-pdf", ResumeMimeType.PDF.value)},
    )
    assert resp_spoof.status_code == 422

    # Encrypted PDF -> 422
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("pw")
    enc_buf = io.BytesIO()
    writer.write(enc_buf)
    resp_enc_pdf = await resume_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("enc.pdf", enc_buf.getvalue(), ResumeMimeType.PDF.value)},
    )
    assert resp_enc_pdf.status_code == 422

    # OLE2 encrypted DOCX -> 422
    resp_ole2 = await resume_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={
            "file": (
                "enc.docx",
                b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1" + b"\x00" * 64,
                ResumeMimeType.DOCX.value,
            )
        },
    )
    assert resp_ole2.status_code == 422

    # DOCX ZIP-bomb (> 100:1 ratio over > 1 MiB) -> 422
    bomb_buf = io.BytesIO()
    with zipfile.ZipFile(bomb_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", "A" * 2_000_000)
    resp_bomb = await resume_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("bomb.docx", bomb_buf.getvalue(), ResumeMimeType.DOCX.value)},
    )
    assert resp_bomb.status_code == 422

    # No rows or stored files created from rejected uploads
    with Session(db_engine) as session:
        assert session.scalars(select(Resume)).all() == []
    if test_settings.storage_root.exists():
        assert list(test_settings.storage_root.rglob("*")) == []


@pytest.mark.asyncio
async def test_master_swap_archive_list_download_ownership_and_deletion_retention(
    resume_client: httpx.AsyncClient,
    test_settings: Settings,
    db_engine: Engine,
) -> None:
    headers = _auth_headers(test_settings)
    pdf_v1 = _make_pdf_bytes(["Summary", "Version One"])
    pdf_v2 = _make_pdf_bytes(["Summary", "Version Two"])
    pdf_v3 = _make_pdf_bytes(["Summary", "Version Three"])

    r1 = (
        await resume_client.post(
            "/api/v1/resumes/upload",
            headers=headers,
            files={"file": ("v1.pdf", pdf_v1, ResumeMimeType.PDF.value)},
            data={"version_label": "Alpha v1"},
        )
    ).json()
    r2 = (
        await resume_client.post(
            "/api/v1/resumes/upload",
            headers=headers,
            files={"file": ("v2.pdf", pdf_v2, ResumeMimeType.PDF.value)},
            data={"version_label": "Beta v2"},
        )
    ).json()
    r3 = (
        await resume_client.post(
            "/api/v1/resumes/upload",
            headers=headers,
            files={"file": ("v3.pdf", pdf_v3, ResumeMimeType.PDF.value)},
            data={"version_label": "Gamma v3"},
        )
    ).json()

    # set-master requires confirm_master_designation=True
    bad_confirm = await resume_client.post(
        f"/api/v1/resumes/{r1['id']}/set-master",
        headers=headers,
        json={"confirm_master_designation": False},
    )
    assert bad_confirm.status_code == 422

    # Designate v1 as master
    m1 = await resume_client.post(
        f"/api/v1/resumes/{r1['id']}/set-master",
        headers=headers,
        json={"confirm_master_designation": True},
    )
    assert m1.status_code == 200
    assert m1.json()["is_master"] is True

    # Atomically swap master to v2 -> v1 is archived, v1 file preserved
    m2 = await resume_client.post(
        f"/api/v1/resumes/{r2['id']}/set-master",
        headers=headers,
        json={"confirm_master_designation": True},
    )
    assert m2.status_code == 200
    assert m2.json()["is_master"] is True
    assert m2.json()["archived_at"] is None

    v1_detail = (await resume_client.get(f"/api/v1/resumes/{r1['id']}", headers=headers)).json()
    assert v1_detail["is_master"] is False
    assert v1_detail["archived_at"] is not None

    # v1 physical file is still preserved and downloadable
    v1_dl = await resume_client.get(f"/api/v1/resumes/{r1['id']}/download", headers=headers)
    assert v1_dl.status_code == 200
    assert v1_dl.content == pdf_v1
    assert v1_dl.headers["content-disposition"] == 'attachment; filename="v1.pdf"'
    assert v1_dl.headers["x-content-type-options"] == "nosniff"
    assert v1_dl.headers["cache-control"] == "private, no-store"

    # Pagination + include_archived + sort allowlist
    default_list = (await resume_client.get("/api/v1/resumes", headers=headers)).json()
    assert default_list["total"] == 2
    assert {item["id"] for item in default_list["items"]} == {r2["id"], r3["id"]}

    all_list = (
        await resume_client.get(
            "/api/v1/resumes",
            headers=headers,
            params={"include_archived": "true", "sort_by": "version_label", "sort_order": "asc"},
        )
    ).json()
    assert all_list["total"] == 3
    assert [item["version_label"] for item in all_list["items"]] == [
        "Alpha v1",
        "Beta v2",
        "Gamma v3",
    ]

    bad_sort = await resume_client.get(
        "/api/v1/resumes",
        headers=headers,
        params={"sort_by": "file_path"},
    )
    assert bad_sort.status_code == 422

    # Archive active master -> 409; delete active master -> 409
    arch_master = await resume_client.post(f"/api/v1/resumes/{r2['id']}/archive", headers=headers)
    assert arch_master.status_code == 409
    del_master = await resume_client.delete(f"/api/v1/resumes/{r2['id']}", headers=headers)
    assert del_master.status_code == 409

    # Archive non-master v3 -> 200
    arch_v3 = await resume_client.post(f"/api/v1/resumes/{r3['id']}/archive", headers=headers)
    assert arch_v3.status_code == 200
    assert arch_v3.json()["archived_at"] is not None

    # Delete unreferenced non-master v1 -> 204, physical file purged, metadata row retained
    with Session(db_engine) as session:
        v1_row = session.get(Resume, uuid.UUID(r1["id"]))
        assert v1_row is not None
        v1_disk_path = (test_settings.storage_root / v1_row.file_path).resolve()
        assert v1_disk_path.is_file()

    del_v1 = await resume_client.delete(f"/api/v1/resumes/{r1['id']}", headers=headers)
    assert del_v1.status_code == 204
    assert not v1_disk_path.exists()

    with Session(db_engine) as session:
        v1_after = session.get(Resume, uuid.UUID(r1["id"]))
        assert v1_after is not None
        assert v1_after.deleted_at is not None
        assert v1_after.file_purged_at is not None
        assert v1_after.parsed_text is None
        assert v1_after.parsed_payload is None
        assert v1_after.file_hash == hashlib.sha256(pdf_v1).hexdigest()

    # Deleted resume -> 404 on detail, download, and repeat delete; 409 on set-master/archive
    assert (
        await resume_client.get(f"/api/v1/resumes/{r1['id']}", headers=headers)
    ).status_code == 404
    assert (
        await resume_client.get(f"/api/v1/resumes/{r1['id']}/download", headers=headers)
    ).status_code == 404
    assert (
        await resume_client.delete(f"/api/v1/resumes/{r1['id']}", headers=headers)
    ).status_code == 404
    assert (
        await resume_client.post(
            f"/api/v1/resumes/{r1['id']}/set-master",
            headers=headers,
            json={"confirm_master_designation": True},
        )
    ).status_code == 409

    # Delete referenced non-master v3 (linked to active GeneratedDocument) -> physical file kept
    with Session(db_engine) as session:
        v3_row = session.get(Resume, uuid.UUID(r3["id"]))
        assert v3_row is not None
        v3_disk_path = (test_settings.storage_root / v3_row.file_path).resolve()
        gen_doc = GeneratedDocument(
            candidate_id=v3_row.candidate_id,
            source_resume_id=v3_row.id,
            doc_type=GeneratedDocType.RESUME_PDF.value,
            title="Tailored Resume",
            file_path=f"generated/{uuid.uuid4()}.pdf",
            file_hash="a" * 64,
            file_size_bytes=123,
            mime_type=ResumeMimeType.PDF.value,
            factual_verification_passed=True,
        )
        session.add(gen_doc)
        session.commit()

    del_v3 = await resume_client.delete(f"/api/v1/resumes/{r3['id']}", headers=headers)
    assert del_v3.status_code == 204
    assert v3_disk_path.is_file()
    with Session(db_engine) as session:
        v3_after = session.get(Resume, uuid.UUID(r3["id"]))
        assert v3_after is not None
        assert v3_after.deleted_at is not None
        assert v3_after.file_purged_at is None

    # Ownership isolation: unowned resume belonging to an inactive profile returns 404
    with Session(db_engine) as session:
        other_profile = CandidateProfile(full_name="Other User", is_active=False)
        session.add(other_profile)
        session.flush()
        other_resume = Resume(
            candidate_id=other_profile.id,
            version_label="Other",
            original_filename="other.pdf",
            file_path=f"resumes/{other_profile.id}/{uuid.uuid4()}.pdf",
            file_hash="b" * 64,
            file_size_bytes=100,
            mime_type=ResumeMimeType.PDF.value,
        )
        session.add(other_resume)
        session.commit()
        other_id = other_resume.id

    assert (
        await resume_client.get(f"/api/v1/resumes/{other_id}", headers=headers)
    ).status_code == 404
    assert (
        await resume_client.post(
            f"/api/v1/resumes/{other_id}/set-master",
            headers=headers,
            json={"confirm_master_designation": True},
        )
    ).status_code == 404
    assert (
        await resume_client.post(f"/api/v1/resumes/{other_id}/archive", headers=headers)
    ).status_code == 404
    assert (
        await resume_client.delete(f"/api/v1/resumes/{other_id}", headers=headers)
    ).status_code == 404
    assert (
        await resume_client.get(f"/api/v1/resumes/{other_id}/download", headers=headers)
    ).status_code == 404
