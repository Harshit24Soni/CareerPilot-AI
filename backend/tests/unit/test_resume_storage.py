"""Unit tests for resume filename sanitization, streaming caps, and PDF/DOCX safety."""

from __future__ import annotations

import io
import os
import uuid
import zipfile
from pathlib import Path

import docx
import pytest
from pypdf import PdfWriter

from app.core.exceptions import AppError, ForbiddenError, NotFoundError, ValidationAppError
from app.core.security import resolve_safe_storage_path
from app.modules.resume.models import MAX_RESUME_FILE_SIZE_BYTES, ResumeMimeType, ResumeSectionType
from app.modules.resume.storage import (
    MAX_DOCX_ZIP_ENTRIES,
    OLE2_MAGIC,
    build_resume_storage_key,
    classify_section_heading,
    inspect_and_extract_docx,
    inspect_and_extract_pdf,
    purge_private_resume_file,
    read_bounded_upload_bytes,
    read_private_resume_file,
    safe_ascii_content_disposition_filename,
    sanitize_original_filename,
    sanitize_version_label,
    segment_resume_sections,
    validate_and_extract_resume,
    validate_docx_zip_archive,
    validate_extension_and_mime,
    write_private_resume_file,
)


def build_minimal_pdf_bytes(lines: list[str]) -> bytes:
    """Create a minimal valid single-page PDF containing readable text lines."""
    escaped = [
        line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines
    ]
    text_ops = ["BT", "/F1 11 Tf", "50 750 Td"]
    for idx, line in enumerate(escaped):
        if idx > 0:
            text_ops.append("0 -14 Td")
        text_ops.append(f"({line}) Tj")
    text_ops.append("ET")
    stream_bytes = "\n".join(text_ops).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        (
            b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\n"
            b"endobj\n"
        ),
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = []
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for offset in offsets:
        buf.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
        .encode("ascii")
    )
    return buf.getvalue()


def build_minimal_docx_bytes(
    paragraphs: list[str],
    table_rows: list[list[str]] | None = None,
) -> bytes:
    """Create a valid in-memory DOCX document with paragraphs and optional table rows."""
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


def _build_zip_bytes(entries: list[tuple[str, bytes, int, int]]) -> bytes:
    """Build a ZIP byte buffer from `(filename, content, compression, external_attr)` tuples."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, content, compression, ext_attr in entries:
            info = zipfile.ZipInfo(filename=name)
            info.compress_type = compression
            info.external_attr = ext_attr
            zf.writestr(info, content)
    return buf.getvalue()


class _FakeUploadFile:
    """Minimal async chunked upload reader mimicking `fastapi.UploadFile`."""

    def __init__(self, payload: bytes) -> None:
        self._stream = io.BytesIO(payload)
        self.read_calls = 0

    async def read(self, size: int = -1) -> bytes:
        self.read_calls += 1
        return self._stream.read(size)


def test_sanitize_original_filename_strips_traversal_and_control_chars() -> None:
    assert sanitize_original_filename("../../evil.pdf") == "evil.pdf"
    assert sanitize_original_filename("..\\..\\secret\\cv.docx") == "cv.docx"
    assert sanitize_original_filename("C:\\Users\\user\\my\r\n_resume.pdf") == "my_resume.pdf"

    long_name = f"{'a' * 300}.pdf"
    sanitized_long = sanitize_original_filename(long_name)
    assert len(sanitized_long) <= 255
    assert sanitized_long.endswith(".pdf")

    with pytest.raises(ValidationAppError):
        sanitize_original_filename(None)
    with pytest.raises(ValidationAppError):
        sanitize_original_filename("resume\x00.pdf")
    with pytest.raises(ValidationAppError):
        sanitize_original_filename("..")


def test_sanitize_version_label_and_content_disposition() -> None:
    assert sanitize_version_label("  Backend v1\n ", fallback_filename="cv.pdf") == "Backend v1"
    assert sanitize_version_label("   ", fallback_filename="Harshit_Resume.pdf") == "Harshit_Resume"
    assert safe_ascii_content_disposition_filename('my "evil";\r\ncv.pdf') == "my _evil_cv.pdf"


def test_validate_extension_and_mime() -> None:
    assert validate_extension_and_mime("resume.PDF", "application/pdf") == (
        ".pdf",
        ResumeMimeType.PDF.value,
    )
    assert validate_extension_and_mime(
        "resume.docx",
        f"{ResumeMimeType.DOCX.value}; charset=binary",
    ) == (".docx", ResumeMimeType.DOCX.value)

    for bad_name, bad_mime in [
        ("resume.txt", "text/plain"),
        ("resume.exe", "application/octet-stream"),
        ("resume.pdf", "text/plain"),
        ("resume.docx", ResumeMimeType.PDF.value),
        ("resume.pdf", None),
    ]:
        with pytest.raises(ValidationAppError):
            validate_extension_and_mime(bad_name, bad_mime)


@pytest.mark.asyncio
async def test_read_bounded_upload_bytes_limits() -> None:
    with pytest.raises(ValidationAppError) as empty_exc:
        await read_bounded_upload_bytes(_FakeUploadFile(b""))  # type: ignore[arg-type]
    assert empty_exc.value.status_code == 422

    exact = await read_bounded_upload_bytes(
        _FakeUploadFile(b"x" * 1024),  # type: ignore[arg-type]
        max_bytes=1024,
    )
    assert len(exact) == 1024

    oversized_reader = _FakeUploadFile(b"x" * (MAX_RESUME_FILE_SIZE_BYTES + 200_000))
    with pytest.raises(AppError) as too_large_exc:
        await read_bounded_upload_bytes(oversized_reader)  # type: ignore[arg-type]
    assert too_large_exc.value.status_code == 413
    assert too_large_exc.value.error_type.endswith("/payload-too-large")


def test_pdf_validation_rejects_spoofed_ole2_corrupt_and_encrypted() -> None:
    with pytest.raises(ValidationAppError):
        inspect_and_extract_pdf(b"not a pdf document")
    with pytest.raises(ValidationAppError):
        inspect_and_extract_pdf(OLE2_MAGIC + b"\x00" * 32)
    with pytest.raises(ValidationAppError):
        inspect_and_extract_pdf(b"%PDF-1.4\n1 0 obj\n<<broken>>")

    # Real password-protected PDF
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("secret-pass")
    enc_buf = io.BytesIO()
    writer.write(enc_buf)
    with pytest.raises(ValidationAppError) as enc_exc:
        inspect_and_extract_pdf(enc_buf.getvalue())
    assert "encrypted" in enc_exc.value.detail.lower()


def test_pdf_baseline_extraction_and_sections() -> None:
    pdf_bytes = build_minimal_pdf_bytes(
        [
            "Harshit Soni",
            "Education",
            "B.Tech CSE Medicaps University 2023-2027",
            "Skills",
            "Python FastAPI PostgreSQL",
            "Projects",
            "CareerPilot AI Backend",
        ]
    )
    result = validate_and_extract_resume(pdf_bytes, extension=".pdf")
    assert "Medicaps University" in result.parsed_text
    assert result.parsed_payload == {
        "extractor": "deterministic_baseline",
        "origin": "RESUME_EXTRACTED",
        "requires_verification": True,
        "section_count": len(result.sections),
        "verified": False,
    }
    section_types = [s.section_type for s in result.sections]
    assert ResumeSectionType.OTHER.value in section_types
    assert ResumeSectionType.EDUCATION.value in section_types
    assert ResumeSectionType.SKILLS.value in section_types
    assert ResumeSectionType.PROJECTS.value in section_types


def test_docx_validation_rejects_ole2_spoofed_missing_parts_and_malformed_xml() -> None:
    with pytest.raises(ValidationAppError):
        inspect_and_extract_docx(OLE2_MAGIC + b"\x00" * 32)
    with pytest.raises(ValidationAppError):
        inspect_and_extract_docx(b"%PDF-1.4\nfake")

    missing_doc = _build_zip_bytes(
        [("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0)]
    )
    with pytest.raises(ValidationAppError):
        validate_docx_zip_archive(missing_doc)

    malformed_xml = _build_zip_bytes(
        [
            ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0),
            ("word/document.xml", b"<broken", zipfile.ZIP_DEFLATED, 0),
        ]
    )
    with pytest.raises(ValidationAppError):
        inspect_and_extract_docx(malformed_xml)


def test_docx_zip_bomb_and_traversal_protections() -> None:
    # 1) > 250 entries
    many_entries = [
        ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0),
        ("word/document.xml", b"<w:document/>", zipfile.ZIP_DEFLATED, 0),
    ] + [
        (f"word/extra_{i}.xml", b"ok", zipfile.ZIP_DEFLATED, 0)
        for i in range(MAX_DOCX_ZIP_ENTRIES)
    ]
    with pytest.raises(ValidationAppError):
        validate_docx_zip_archive(_build_zip_bytes(many_entries))

    # 2) Zip-slip traversal entry
    zip_slip = _build_zip_bytes(
        [
            ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0),
            ("word/document.xml", b"<w:document/>", zipfile.ZIP_DEFLATED, 0),
            ("../evil.txt", b"boom", zipfile.ZIP_DEFLATED, 0),
        ]
    )
    with pytest.raises(ValidationAppError):
        validate_docx_zip_archive(zip_slip)

    # 3) Symlink entry
    symlink_zip = _build_zip_bytes(
        [
            ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0),
            ("word/document.xml", b"<w:document/>", zipfile.ZIP_DEFLATED, 0),
            ("word/link.txt", b"/etc/passwd", zipfile.ZIP_STORED, 0o120777 << 16),
        ]
    )
    with pytest.raises(ValidationAppError):
        validate_docx_zip_archive(symlink_zip)

    # 4) Compression ratio > 100:1 above 1 MiB
    high_ratio = _build_zip_bytes(
        [
            ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0),
            ("word/document.xml", b"A" * 2_000_000, zipfile.ZIP_DEFLATED, 0),
        ]
    )
    with pytest.raises(ValidationAppError):
        validate_docx_zip_archive(high_ratio)

    # 5) Single entry > 10 MiB (test incompressible-ish chunk > 10 MiB)
    large_single = _build_zip_bytes(
        [
            ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0),
            ("word/document.xml", b"<w:document/>", zipfile.ZIP_DEFLATED, 0),
            ("word/media/big.bin", b"0123456789abcdef" * 700_000, zipfile.ZIP_STORED, 0),
        ]
    )
    with pytest.raises(ValidationAppError):
        validate_docx_zip_archive(large_single)

    # 6) Total > 25 MiB across multiple entries (each < 10 MiB)
    entry_9mib = os.urandom(9 * 1024 * 1024)
    over_25mib = _build_zip_bytes(
        [
            ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED, 0),
            ("word/document.xml", b"<w:document/>", zipfile.ZIP_DEFLATED, 0),
            ("word/media/part1.bin", entry_9mib, zipfile.ZIP_STORED, 0),
            ("word/media/part2.bin", entry_9mib, zipfile.ZIP_STORED, 0),
            ("word/media/part3.bin", entry_9mib, zipfile.ZIP_STORED, 0),
        ]
    )
    with pytest.raises(ValidationAppError):
        validate_docx_zip_archive(over_25mib)


def test_docx_extraction_handles_paragraphs_and_tables() -> None:
    docx_bytes = build_minimal_docx_bytes(
        paragraphs=[
            "Summary",
            "Backend engineering student.",
            "Experience",
            "Software Intern at ExampleCorp",
        ],
        table_rows=[["Skills", "Python, FastAPI, PostgreSQL"]],
    )
    result = validate_and_extract_resume(docx_bytes, extension=".docx")
    assert "Backend engineering student." in result.parsed_text
    assert "Python, FastAPI, PostgreSQL" in result.parsed_text
    assert [s.section_type for s in result.sections] == [
        ResumeSectionType.SUMMARY.value,
        ResumeSectionType.EXPERIENCE.value,
    ]
    assert classify_section_heading("Certifications:") == ResumeSectionType.CERTIFICATIONS.value
    assert segment_resume_sections("") == []


def test_private_storage_key_and_containment(tmp_path: Path) -> None:
    cid = uuid.uuid4()
    key = build_resume_storage_key(cid, ".pdf")
    assert key.startswith(f"resumes/{cid}/") and key.endswith(".pdf")

    written = write_private_resume_file(tmp_path, key, b"%PDF-1.4\ntest")
    assert written.is_file()
    assert read_private_resume_file(tmp_path, key) == written
    assert purge_private_resume_file(tmp_path, key) is True
    assert purge_private_resume_file(tmp_path, key) is False

    with pytest.raises(NotFoundError):
        read_private_resume_file(tmp_path, key)
    with pytest.raises(ForbiddenError):
        resolve_safe_storage_path(tmp_path, "../../evil.pdf")
