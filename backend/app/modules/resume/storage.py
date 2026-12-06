"""Private resume file storage, streaming upload limits, container checks, and baseline parsing."""

from __future__ import annotations

import io
import re
import stat
import uuid
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import docx
from docx.document import Document as DocxDocument
from docx.opc.exceptions import OpcError, PackageNotFoundError
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph
from fastapi import UploadFile
from lxml.etree import LxmlError  # type: ignore[import-untyped]
from pypdf import PdfReader
from pypdf.errors import FileNotDecryptedError, PdfReadError, PdfStreamError

from app.core.exceptions import AppError, ErrorItem, NotFoundError, ValidationAppError
from app.core.security import resolve_safe_storage_path
from app.modules.resume.models import (
    MAX_RESUME_FILE_SIZE_BYTES,
    ResumeMimeType,
    ResumeSectionType,
)

UPLOAD_STREAM_CHUNK_SIZE = 65_536
MAX_DOCX_ZIP_ENTRIES = 250
MAX_DOCX_TOTAL_UNCOMPRESSED_BYTES = 26_214_400  # 25 MiB
MAX_DOCX_SINGLE_ENTRY_BYTES = 10_485_760  # 10 MiB
MAX_DOCX_COMPRESSION_RATIO = 100.0
DOCX_RATIO_THRESHOLD_BYTES = 1_048_576  # 1 MiB
MAX_ORIGINAL_FILENAME_LENGTH = 255
MAX_VERSION_LABEL_LENGTH = 255

OLE2_MAGIC = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"
PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"

ALLOWED_EXTENSION_MIME_MAP: dict[str, str] = {
    ".pdf": ResumeMimeType.PDF.value,
    ".docx": ResumeMimeType.DOCX.value,
}

_SECTION_HEADING_MAP: dict[str, str] = {
    "summary": ResumeSectionType.SUMMARY.value,
    "professional summary": ResumeSectionType.SUMMARY.value,
    "career summary": ResumeSectionType.SUMMARY.value,
    "executive summary": ResumeSectionType.SUMMARY.value,
    "profile": ResumeSectionType.SUMMARY.value,
    "about": ResumeSectionType.SUMMARY.value,
    "about me": ResumeSectionType.SUMMARY.value,
    "objective": ResumeSectionType.SUMMARY.value,
    "career objective": ResumeSectionType.SUMMARY.value,
    "education": ResumeSectionType.EDUCATION.value,
    "academic background": ResumeSectionType.EDUCATION.value,
    "academics": ResumeSectionType.EDUCATION.value,
    "qualifications": ResumeSectionType.EDUCATION.value,
    "educational qualifications": ResumeSectionType.EDUCATION.value,
    "experience": ResumeSectionType.EXPERIENCE.value,
    "work experience": ResumeSectionType.EXPERIENCE.value,
    "professional experience": ResumeSectionType.EXPERIENCE.value,
    "employment": ResumeSectionType.EXPERIENCE.value,
    "employment history": ResumeSectionType.EXPERIENCE.value,
    "work history": ResumeSectionType.EXPERIENCE.value,
    "internships": ResumeSectionType.EXPERIENCE.value,
    "internship experience": ResumeSectionType.EXPERIENCE.value,
    "projects": ResumeSectionType.PROJECTS.value,
    "personal projects": ResumeSectionType.PROJECTS.value,
    "academic projects": ResumeSectionType.PROJECTS.value,
    "technical projects": ResumeSectionType.PROJECTS.value,
    "key projects": ResumeSectionType.PROJECTS.value,
    "selected projects": ResumeSectionType.PROJECTS.value,
    "skills": ResumeSectionType.SKILLS.value,
    "technical skills": ResumeSectionType.SKILLS.value,
    "core competencies": ResumeSectionType.SKILLS.value,
    "technologies": ResumeSectionType.SKILLS.value,
    "tech stack": ResumeSectionType.SKILLS.value,
    "skills and tools": ResumeSectionType.SKILLS.value,
    "programming languages": ResumeSectionType.SKILLS.value,
    "certifications": ResumeSectionType.CERTIFICATIONS.value,
    "certificates": ResumeSectionType.CERTIFICATIONS.value,
    "licenses": ResumeSectionType.CERTIFICATIONS.value,
    "licenses and certifications": ResumeSectionType.CERTIFICATIONS.value,
    "courses and certifications": ResumeSectionType.CERTIFICATIONS.value,
    "achievements": ResumeSectionType.ACHIEVEMENTS.value,
    "awards": ResumeSectionType.ACHIEVEMENTS.value,
    "honors": ResumeSectionType.ACHIEVEMENTS.value,
    "honors and awards": ResumeSectionType.ACHIEVEMENTS.value,
    "accomplishments": ResumeSectionType.ACHIEVEMENTS.value,
    "hackathons": ResumeSectionType.ACHIEVEMENTS.value,
    "extracurricular activities": ResumeSectionType.ACHIEVEMENTS.value,
}

_HEADING_NORMALIZE_RE = re.compile(r"[^a-z0-9\s]+")
_SAFE_ASCII_RE = re.compile(r"[^A-Za-z0-9._ -]+")


@dataclass(frozen=True)
class ExtractedSectionData:
    """Deterministic baseline resume section extracted prior to candidate verification."""

    section_type: str
    heading: str
    display_order: int
    raw_content: str
    structured_content: dict[str, Any]


@dataclass(frozen=True)
class ResumeExtractionResult:
    """Deterministic baseline plain text, provenance payload, and segmented sections."""

    parsed_text: str
    parsed_payload: dict[str, Any]
    sections: list[ExtractedSectionData]


def _strip_control_chars(value: str) -> str:
    return "".join(ch for ch in value if ord(ch) >= 0x20 and ord(ch) != 0x7F)


def sanitize_original_filename(raw_filename: str | None) -> str:
    """Sanitize uploaded display filename by stripping directories, control chars, and length.

    The returned value is strictly for display and `Content-Disposition` headers; it is
    never used to construct filesystem paths.
    """
    if raw_filename is None:
        raise ValidationAppError(
            detail="Uploaded filename is required.",
            errors=[ErrorItem(field="file", code="invalid_filename", message="Filename required.")],
        )
    if "\x00" in raw_filename:
        raise ValidationAppError(
            detail="Uploaded filename contains invalid null bytes.",
            errors=[
                ErrorItem(
                    field="file",
                    code="invalid_filename",
                    message="Filename must not contain null bytes.",
                )
            ],
        )

    cleaned = _strip_control_chars(raw_filename).strip()
    basename = PurePosixPath(PureWindowsPath(cleaned).name).name.strip()
    if not basename or basename in {".", ".."}:
        raise ValidationAppError(
            detail="Uploaded filename is invalid.",
            errors=[ErrorItem(field="file", code="invalid_filename", message="Invalid filename.")],
        )

    if len(basename) > MAX_ORIGINAL_FILENAME_LENGTH:
        suffix = PurePosixPath(basename).suffix
        stem = PurePosixPath(basename).stem
        max_stem_len = max(1, MAX_ORIGINAL_FILENAME_LENGTH - len(suffix))
        basename = f"{stem[:max_stem_len]}{suffix}"[:MAX_ORIGINAL_FILENAME_LENGTH]
    return basename


def sanitize_version_label(raw_label: str | None, *, fallback_filename: str) -> str:
    """Return a clean non-empty version label defaulting to sanitized filename stem."""
    if raw_label is not None:
        cleaned = _strip_control_chars(raw_label).strip()
        if cleaned:
            return cleaned[:MAX_VERSION_LABEL_LENGTH]
    stem = PurePosixPath(fallback_filename).stem.strip()
    return (stem or "Resume")[:MAX_VERSION_LABEL_LENGTH]


def safe_ascii_content_disposition_filename(filename: str) -> str:
    """Build a header-safe ASCII filename for `Content-Disposition: attachment`."""
    sanitized = sanitize_original_filename(filename)
    ext = PurePosixPath(sanitized).suffix.lower()
    stem = PurePosixPath(sanitized).stem
    ascii_stem = _SAFE_ASCII_RE.sub("_", stem).strip(" ._") or "resume"
    safe_ext = ext if ext in ALLOWED_EXTENSION_MIME_MAP else ""
    combined = f"{ascii_stem}{safe_ext}"
    return combined[:150]


def validate_extension_and_mime(
    original_filename: str,
    content_type: str | None,
) -> tuple[str, str]:
    """Verify `.pdf` or `.docx` extension and matching MIME type."""
    ext = PurePosixPath(original_filename).suffix.lower()
    expected_mime = ALLOWED_EXTENSION_MIME_MAP.get(ext)
    if expected_mime is None:
        raise ValidationAppError(
            detail="Only .pdf and .docx resume files are supported.",
            errors=[
                ErrorItem(
                    field="file",
                    code="unsupported_file_extension",
                    message="Supported file extensions are .pdf and .docx.",
                )
            ],
        )

    normalized_mime = (content_type or "").split(";", 1)[0].strip().lower()
    if normalized_mime != expected_mime:
        raise ValidationAppError(
            detail="Uploaded file MIME type does not match its extension.",
            errors=[
                ErrorItem(
                    field="file",
                    code="mime_type_mismatch",
                    message=f"Expected Content-Type '{expected_mime}' for '{ext}' upload.",
                )
            ],
        )
    return ext, expected_mime


async def read_bounded_upload_bytes(
    upload_file: UploadFile,
    *,
    max_bytes: int = MAX_RESUME_FILE_SIZE_BYTES,
) -> bytes:
    """Read uploaded bytes in bounded chunks, aborting early above `max_bytes` (413) or 0 (422)."""
    chunks: list[bytes] = []
    total_read = 0
    while True:
        chunk = await upload_file.read(UPLOAD_STREAM_CHUNK_SIZE)
        if not chunk:
            break
        total_read += len(chunk)
        if total_read > max_bytes:
            raise AppError(
                status_code=413,
                error_slug="payload-too-large",
                title="Payload Too Large",
                detail=f"Uploaded file exceeds the {max_bytes // (1024 * 1024)} MiB maximum limit.",
            )
        chunks.append(chunk)

    if total_read == 0:
        raise ValidationAppError(
            detail="Uploaded file is empty (0 bytes).",
            errors=[
                ErrorItem(
                    field="file",
                    code="empty_file",
                    message="Uploaded resume file must not be empty.",
                )
            ],
        )
    return b"".join(chunks)


def _reject_ole2_if_present(data: bytes) -> None:
    if data.startswith(OLE2_MAGIC):
        raise ValidationAppError(
            detail="Encrypted or legacy OLE2 Office containers are not supported.",
            errors=[
                ErrorItem(
                    field="file",
                    code="encrypted_or_unsupported_container",
                    message="Password-protected or legacy binary Office containers are rejected.",
                )
            ],
        )


def inspect_and_extract_pdf(data: bytes) -> str:
    """Validate PDF magic bytes, reject encrypted/corrupt PDFs, and extract plain text."""
    _reject_ole2_if_present(data)
    leading = data[:1024].lstrip(b"\xef\xbb\xbf \t\r\n")
    if not leading.startswith(PDF_MAGIC):
        raise ValidationAppError(
            detail="Uploaded file does not have a valid PDF signature.",
            errors=[
                ErrorItem(
                    field="file",
                    code="invalid_pdf_signature",
                    message="File bytes must start with a valid %PDF- header.",
                )
            ],
        )

    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise ValidationAppError(
                detail="Encrypted or password-protected PDF documents are not supported.",
                errors=[
                    ErrorItem(
                        field="file",
                        code="encrypted_pdf",
                        message="Remove password protection before uploading.",
                    )
                ],
            )
        if len(reader.pages) == 0:
            raise ValidationAppError(
                detail="Uploaded PDF appears corrupted or unreadable.",
                errors=[
                    ErrorItem(
                        field="file",
                        code="corrupted_pdf",
                        message="PDF contains no readable pages.",
                    )
                ],
            )
        page_texts = [page.extract_text() or "" for page in reader.pages]
    except ValidationAppError:
        raise
    except FileNotDecryptedError as exc:
        raise ValidationAppError(
            detail="Encrypted or password-protected PDF documents are not supported.",
            errors=[
                ErrorItem(
                    field="file",
                    code="encrypted_pdf",
                    message="Remove password protection before uploading.",
                )
            ],
        ) from exc
    except (
        PdfReadError,
        PdfStreamError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        EOFError,
        OSError,
        zlib.error,
    ) as exc:
        raise ValidationAppError(
            detail="Uploaded PDF appears corrupted or unreadable.",
            errors=[
                ErrorItem(
                    field="file",
                    code="corrupted_pdf",
                    message="PDF structure could not be parsed cleanly.",
                )
            ],
        ) from exc

    return "\n".join(text.strip() for text in page_texts if text and text.strip()).strip()


def _validate_zip_entry_safety(info: zipfile.ZipInfo) -> None:
    name = info.filename
    if not name or "\x00" in name:
        raise ValidationAppError(
            detail="Uploaded DOCX archive contains an invalid entry path.",
            errors=[
                ErrorItem(
                    field="file",
                    code="unsafe_docx_archive",
                    message="Archive entry name is empty or contains null bytes.",
                )
            ],
        )
    if name.startswith(("/", "\\")) or ":" in name:
        raise ValidationAppError(
            detail="Uploaded DOCX archive contains an unsafe absolute or drive entry path.",
            errors=[
                ErrorItem(
                    field="file",
                    code="unsafe_docx_archive",
                    message="Archive entries must use safe relative paths.",
                )
            ],
        )

    posix_path = PurePosixPath(name)
    win_path = PureWindowsPath(name)
    if (
        posix_path.is_absolute()
        or win_path.is_absolute()
        or bool(win_path.drive)
        or ".." in posix_path.parts
        or ".." in win_path.parts
    ):
        raise ValidationAppError(
            detail="Uploaded DOCX archive contains a path-traversal entry.",
            errors=[
                ErrorItem(
                    field="file",
                    code="unsafe_docx_archive",
                    message="Archive entries must not contain '..' or absolute paths.",
                )
            ],
        )

    unix_mode = info.external_attr >> 16
    if stat.S_ISLNK(unix_mode):
        raise ValidationAppError(
            detail="Uploaded DOCX archive contains unsupported symbolic links.",
            errors=[
                ErrorItem(
                    field="file",
                    code="unsafe_docx_archive",
                    message="Symbolic links are not permitted inside DOCX archives.",
                )
            ],
        )


def _check_ratio(actual_bytes: int, compressed_bytes: int) -> None:
    if actual_bytes <= DOCX_RATIO_THRESHOLD_BYTES:
        return
    if compressed_bytes <= 0 or (actual_bytes / compressed_bytes) > MAX_DOCX_COMPRESSION_RATIO:
        raise ValidationAppError(
            detail="Uploaded DOCX failed archive compression ratio safety validation.",
            errors=[
                ErrorItem(
                    field="file",
                    code="docx_zip_bomb_detected",
                    message="Archive entry exceeds maximum safe compression ratio.",
                )
            ],
        )


def validate_docx_zip_archive(data: bytes) -> None:
    """Enforce ZIP magic, entry bounds, traversal/symlink guards, and chunked bomb checks."""
    _reject_ole2_if_present(data)
    if not data.startswith(ZIP_MAGIC):
        raise ValidationAppError(
            detail="Uploaded file does not have a valid DOCX/ZIP signature.",
            errors=[
                ErrorItem(
                    field="file",
                    code="invalid_docx_signature",
                    message="DOCX files must start with a valid ZIP header.",
                )
            ],
        )

    try:
        with zipfile.ZipFile(io.BytesIO(data), mode="r") as archive:
            infos = archive.infolist()
            if len(infos) > MAX_DOCX_ZIP_ENTRIES:
                raise ValidationAppError(
                    detail="Uploaded DOCX exceeds the maximum allowed archive entry count.",
                    errors=[
                        ErrorItem(
                            field="file",
                            code="docx_zip_bomb_detected",
                            message=f"Archive must contain at most {MAX_DOCX_ZIP_ENTRIES} entries.",
                        )
                    ],
                )

            entry_names: set[str] = set()
            for info in infos:
                _validate_zip_entry_safety(info)
                entry_names.add(info.filename)

            if "[Content_Types].xml" not in entry_names or "word/document.xml" not in entry_names:
                raise ValidationAppError(
                    detail="Uploaded DOCX is missing required Word document components.",
                    errors=[
                        ErrorItem(
                            field="file",
                            code="invalid_docx_structure",
                            message="Missing [Content_Types].xml or word/document.xml.",
                        )
                    ],
                )

            total_uncompressed = 0
            for info in infos:
                if info.file_size > MAX_DOCX_SINGLE_ENTRY_BYTES:
                    raise ValidationAppError(
                        detail="Uploaded DOCX entry exceeds maximum uncompressed entry size.",
                        errors=[
                            ErrorItem(
                                field="file",
                                code="docx_zip_bomb_detected",
                                message="Single DOCX archive entry exceeds 10 MiB limit.",
                            )
                        ],
                    )
                entry_actual = 0
                with archive.open(info, "r") as member:
                    while True:
                        chunk = member.read(UPLOAD_STREAM_CHUNK_SIZE)
                        if not chunk:
                            break
                        entry_actual += len(chunk)
                        total_uncompressed += len(chunk)
                        if entry_actual > MAX_DOCX_SINGLE_ENTRY_BYTES:
                            raise ValidationAppError(
                                detail=(
                                    "Uploaded DOCX entry exceeds maximum uncompressed entry size."
                                ),
                                errors=[
                                    ErrorItem(
                                        field="file",
                                        code="docx_zip_bomb_detected",
                                        message="Single DOCX archive entry exceeds 10 MiB limit.",
                                    )
                                ],
                            )
                        if total_uncompressed > MAX_DOCX_TOTAL_UNCOMPRESSED_BYTES:
                            raise ValidationAppError(
                                detail=(
                                    "Uploaded DOCX exceeds maximum total uncompressed archive size."
                                ),
                                errors=[
                                    ErrorItem(
                                        field="file",
                                        code="docx_zip_bomb_detected",
                                        message=(
                                            "Total DOCX uncompressed size exceeds 25 MiB limit."
                                        ),
                                    )
                                ],
                            )
                _check_ratio(entry_actual, info.compress_size)
            _check_ratio(total_uncompressed, len(data))
    except ValidationAppError:
        raise
    except RuntimeError as exc:
        message = str(exc).lower()
        if "encrypted" in message or "password" in message:
            raise ValidationAppError(
                detail="Encrypted or password-protected DOCX documents are not supported.",
                errors=[
                    ErrorItem(
                        field="file",
                        code="encrypted_docx",
                        message="Remove password protection before uploading.",
                    )
                ],
            ) from exc
        raise ValidationAppError(
            detail="Uploaded DOCX archive appears corrupted or unreadable.",
            errors=[
                ErrorItem(
                    field="file",
                    code="corrupted_docx",
                    message="DOCX archive could not be read cleanly.",
                )
            ],
        ) from exc
    except (zipfile.BadZipFile, EOFError, KeyError, ValueError, OSError, zlib.error) as exc:
        raise ValidationAppError(
            detail="Uploaded DOCX archive appears corrupted or unreadable.",
            errors=[
                ErrorItem(
                    field="file",
                    code="corrupted_docx",
                    message="DOCX archive could not be parsed cleanly.",
                )
            ],
        ) from exc


def _extract_docx_body_lines(document: DocxDocument) -> list[str]:
    lines: list[str] = []
    body = document.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            text = Paragraph(child, document).text.strip()
            if text:
                lines.append(text)
        elif isinstance(child, CT_Tbl):
            table = Table(child, document)
            for row in table.rows:
                seen_cells: set[int] = set()
                row_parts: list[str] = []
                for cell in row.cells:
                    tc_id = id(cell._tc)
                    if tc_id in seen_cells:
                        continue
                    seen_cells.add(tc_id)
                    cell_text = " ".join(
                        part.strip() for part in cell.text.splitlines() if part.strip()
                    )
                    if cell_text:
                        row_parts.append(cell_text)
                if row_parts:
                    lines.append(" | ".join(row_parts))
    return lines


def inspect_and_extract_docx(data: bytes) -> str:
    """Validate DOCX ZIP limits first, then parse paragraphs and tables via `python-docx`."""
    validate_docx_zip_archive(data)
    try:
        document = docx.Document(io.BytesIO(data))
        lines = _extract_docx_body_lines(document)
    except (
        PackageNotFoundError,
        OpcError,
        LxmlError,
        KeyError,
        ValueError,
        TypeError,
        AttributeError,
        EOFError,
        OSError,
    ) as exc:
        raise ValidationAppError(
            detail="Uploaded DOCX appears corrupted or contains malformed XML.",
            errors=[
                ErrorItem(
                    field="file",
                    code="corrupted_docx",
                    message="DOCX document contents could not be parsed cleanly.",
                )
            ],
        ) from exc
    return "\n".join(lines).strip()


def classify_section_heading(line: str) -> str | None:
    """Return canonical `ResumeSectionType` if `line` matches a deterministic section heading."""
    cleaned = line.strip()
    if not cleaned or len(cleaned) > 60:
        return None
    normalized = _HEADING_NORMALIZE_RE.sub(" ", cleaned.lower().replace("&", " and "))
    normalized = " ".join(normalized.split())
    if not normalized or len(normalized.split()) > 6:
        return None
    return _SECTION_HEADING_MAP.get(normalized)


def segment_resume_sections(parsed_text: str) -> list[ExtractedSectionData]:
    """Segment plain resume text into ordered deterministic `ResumeSection` records."""
    if not parsed_text.strip():
        return []

    raw_lines = [line.strip() for line in parsed_text.splitlines() if line.strip()]
    buckets: list[tuple[str, str, list[str]]] = []
    current_type = ResumeSectionType.OTHER.value
    current_heading = "Header / Summary"
    current_lines: list[str] = []

    for line in raw_lines:
        matched_type = classify_section_heading(line)
        if matched_type is not None:
            if current_lines:
                buckets.append((current_type, current_heading, current_lines))
            current_type = matched_type
            current_heading = line.rstrip(":").strip() or matched_type.title()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        buckets.append((current_type, current_heading, current_lines))
    elif not buckets and raw_lines:
        buckets.append((ResumeSectionType.OTHER.value, "General", raw_lines))

    sections: list[ExtractedSectionData] = []
    for order, (section_type, heading, lines) in enumerate(buckets):
        sections.append(
            ExtractedSectionData(
                section_type=section_type,
                heading=heading,
                display_order=order,
                raw_content="\n".join(lines),
                structured_content={
                    "lines": lines,
                    "origin": "RESUME_EXTRACTED",
                    "verified": False,
                },
            )
        )
    return sections


def validate_and_extract_resume(data: bytes, *, extension: str) -> ResumeExtractionResult:
    """Inspect bytes, extract baseline plain text, and build provenance-tagged sections."""
    if extension == ".pdf":
        parsed_text = inspect_and_extract_pdf(data)
    elif extension == ".docx":
        parsed_text = inspect_and_extract_docx(data)
    else:
        raise ValidationAppError(
            detail="Only .pdf and .docx resume files are supported.",
            errors=[
                ErrorItem(
                    field="file",
                    code="unsupported_file_extension",
                    message="Supported extensions are .pdf and .docx.",
                )
            ],
        )

    sections = segment_resume_sections(parsed_text)
    parsed_payload: dict[str, Any] = {
        "extractor": "deterministic_baseline",
        "origin": "RESUME_EXTRACTED",
        "requires_verification": True,
        "section_count": len(sections),
        "verified": False,
    }
    return ResumeExtractionResult(
        parsed_text=parsed_text,
        parsed_payload=parsed_payload,
        sections=sections,
    )


def build_resume_storage_key(candidate_id: uuid.UUID, extension: str) -> str:
    """Generate a server-side UUID4 relative storage key inside `STORAGE_ROOT`."""
    normalized_ext = extension.lower()
    if normalized_ext not in ALLOWED_EXTENSION_MIME_MAP:
        raise ValidationAppError(
            detail="Unsupported resume file extension.",
            errors=[
                ErrorItem(
                    field="file",
                    code="unsupported_file_extension",
                    message="Supported extensions are .pdf and .docx.",
                )
            ],
        )
    return f"resumes/{candidate_id}/{uuid.uuid4()}{normalized_ext}"


def write_private_resume_file(storage_root: Path, relative_key: str, data: bytes) -> Path:
    """Persist resume bytes strictly inside `storage_root` using server-generated key."""
    target = resolve_safe_storage_path(storage_root, relative_key)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


def read_private_resume_file(storage_root: Path, relative_key: str) -> Path:
    """Resolve and verify an existing private resume file inside `storage_root`."""
    target = resolve_safe_storage_path(storage_root, relative_key)
    if not target.is_file():
        raise NotFoundError(detail="Resume file is unavailable or has been purged.")
    return target


def purge_private_resume_file(storage_root: Path, relative_key: str) -> bool:
    """Safely delete an unreferenced resume file inside `storage_root`."""
    target = resolve_safe_storage_path(storage_root, relative_key)
    if target.is_file():
        target.unlink()
        return True
    return False
