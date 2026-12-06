"""Business logic for private resume ingestion, deterministic parsing, and lifecycle."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.core.models_base import utc_now
from app.core.pagination import PaginatedResponse, PaginationParams
from app.modules.resume.models import Resume, ResumeParseStatus, ResumeSection
from app.modules.resume.repository import (
    ALLOWED_RESUME_SORT_COLUMNS,
    create_audit_log,
    create_resume_with_sections,
    ensure_active_candidate_profile,
    get_active_candidate_profile,
    get_active_master_resume,
    get_owned_resume,
    has_active_generated_document_references,
    list_owned_resumes,
)
from app.modules.resume.schemas import (
    ResumeDetailResponse,
    ResumeSectionResponse,
    ResumeSkillResponse,
    ResumeSummaryResponse,
)
from app.modules.resume.storage import (
    build_resume_storage_key,
    purge_private_resume_file,
    read_bounded_upload_bytes,
    read_private_resume_file,
    safe_ascii_content_disposition_filename,
    sanitize_original_filename,
    sanitize_version_label,
    validate_and_extract_resume,
    validate_extension_and_mime,
    write_private_resume_file,
)

_logger = get_logger("resume.service")


def _resume_audit_snapshot(resume: Resume) -> dict[str, Any]:
    """Return a strictly non-PII resume metadata snapshot for `audit_logs`."""
    return {
        "resume_id": str(resume.id),
        "version_label": resume.version_label,
        "file_hash": resume.file_hash,
        "file_size_bytes": resume.file_size_bytes,
        "mime_type": resume.mime_type,
        "is_master": resume.is_master,
        "parse_status": resume.parse_status,
        "file_purged_at": resume.file_purged_at.isoformat() if resume.file_purged_at else None,
    }


def _to_detail_response(
    resume: Resume,
    *,
    sections: list[ResumeSection] | None = None,
) -> ResumeDetailResponse:
    summary = ResumeSummaryResponse.model_validate(resume)
    loaded_sections = sections if sections is not None else list(resume.sections)
    ordered_sections = sorted(loaded_sections, key=lambda sec: sec.display_order)
    loaded_skills = list(resume.skills) if sections is None else []
    return ResumeDetailResponse(
        **summary.model_dump(),
        parsed_text=resume.parsed_text,
        parsed_payload=resume.parsed_payload,
        sections=[ResumeSectionResponse.model_validate(sec) for sec in ordered_sections],
        skills=[ResumeSkillResponse.model_validate(skill) for skill in loaded_skills],
    )


async def upload_resume(
    session: AsyncSession,
    *,
    settings: Settings,
    actor: str,
    request_id: str | None,
    upload_file: UploadFile,
    version_label: str | None = None,
) -> ResumeDetailResponse:
    """Validate, privately store, deterministically parse, and persist a candidate resume.

    Uploads ALWAYS persist `is_master=False` (ADR-008); master designation requires an
    explicit `POST /api/v1/resumes/{id}/set-master` confirmation call.
    """
    candidate = await ensure_active_candidate_profile(session)

    original_filename = sanitize_original_filename(upload_file.filename)
    extension, mime_type = validate_extension_and_mime(original_filename, upload_file.content_type)
    resolved_label = sanitize_version_label(version_label, fallback_filename=original_filename)

    raw_bytes = await read_bounded_upload_bytes(upload_file)
    extraction = validate_and_extract_resume(raw_bytes, extension=extension)

    file_hash = hashlib.sha256(raw_bytes).hexdigest()
    file_size_bytes = len(raw_bytes)
    storage_key = build_resume_storage_key(candidate.id, extension)

    write_private_resume_file(settings.storage_root, storage_key, raw_bytes)

    now = utc_now()
    resume = Resume(
        candidate_id=candidate.id,
        version_label=resolved_label,
        original_filename=original_filename,
        file_path=storage_key,
        file_hash=file_hash,
        file_size_bytes=file_size_bytes,
        mime_type=mime_type,
        is_master=False,
        parse_status=ResumeParseStatus.PARSED.value,
        parsed_text=extraction.parsed_text,
        parsed_payload=extraction.parsed_payload,
        parse_error=None,
        parsed_at=now,
    )
    section_models = [
        ResumeSection(
            section_type=sec.section_type,
            heading=sec.heading,
            display_order=sec.display_order,
            raw_content=sec.raw_content,
            structured_content=sec.structured_content,
        )
        for sec in extraction.sections
    ]

    try:
        await create_resume_with_sections(session, resume=resume, sections=section_models)
        await create_audit_log(
            session,
            actor=actor,
            action="resume.uploaded",
            entity_type="resume",
            entity_id=resume.id,
            request_id=request_id,
            after_state=_resume_audit_snapshot(resume),
            extra_metadata={"section_count": len(section_models)},
        )
    except Exception:
        purge_private_resume_file(settings.storage_root, storage_key)
        raise

    _logger.info(
        "resume.uploaded",
        extra={
            "context": {
                "resume_id": str(resume.id),
                "candidate_id": str(candidate.id),
                "file_size_bytes": resume.file_size_bytes,
                "mime_type": resume.mime_type,
                "parse_status": resume.parse_status,
                "is_master": resume.is_master,
            }
        },
    )
    return _to_detail_response(resume, sections=section_models)


async def list_resumes(
    session: AsyncSession,
    *,
    include_archived: bool,
    pagination: PaginationParams,
) -> PaginatedResponse[ResumeSummaryResponse]:
    """Return paginated owned non-deleted resumes."""
    sort_by = pagination.validate_sort_by(
        set(ALLOWED_RESUME_SORT_COLUMNS.keys()),
        default="created_at",
    )
    candidate = await get_active_candidate_profile(session)
    if candidate is None:
        return PaginatedResponse.create(
            items=[],
            total=0,
            page=pagination.page,
            page_size=pagination.page_size,
        )

    rows, total = await list_owned_resumes(
        session,
        candidate_id=candidate.id,
        include_archived=include_archived,
        offset=pagination.offset,
        limit=pagination.limit,
        sort_by=sort_by or "created_at",
        sort_order=pagination.sort_order,
    )
    return PaginatedResponse.create(
        items=[ResumeSummaryResponse.model_validate(row) for row in rows],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
    )


async def get_resume_detail(
    session: AsyncSession,
    *,
    resume_id: uuid.UUID,
) -> ResumeDetailResponse:
    """Return owned non-deleted resume detail with sections, skills, and provenance."""
    candidate = await get_active_candidate_profile(session)
    if candidate is None:
        raise NotFoundError(detail="Resume was not found.")

    resume = await get_owned_resume(
        session,
        candidate_id=candidate.id,
        resume_id=resume_id,
        include_deleted=False,
        with_details=True,
    )
    if resume is None:
        raise NotFoundError(detail="Resume was not found.")
    return _to_detail_response(resume)


async def set_master_resume(
    session: AsyncSession,
    *,
    resume_id: uuid.UUID,
    actor: str,
    request_id: str | None,
) -> ResumeSummaryResponse:
    """Atomically designate `resume_id` as the active master resume and archive any prior master."""
    candidate = await get_active_candidate_profile(session)
    if candidate is None:
        raise NotFoundError(detail="Resume was not found.")

    target = await get_owned_resume(
        session,
        candidate_id=candidate.id,
        resume_id=resume_id,
        include_deleted=True,
    )
    if target is None:
        raise NotFoundError(detail="Resume was not found.")
    if target.deleted_at is not None:
        raise ConflictError(detail="Cannot designate a deleted resume as master.")

    target_before = _resume_audit_snapshot(target)
    current_master = await get_active_master_resume(
        session,
        candidate_id=candidate.id,
        for_update=True,
    )
    now = utc_now()
    prior_master_id: str | None = None

    if current_master is not None and current_master.id != target.id:
        prior_before = _resume_audit_snapshot(current_master)
        current_master.is_master = False
        current_master.archived_at = now
        await session.flush()
        prior_master_id = str(current_master.id)
        await create_audit_log(
            session,
            actor=actor,
            action="resume.archived",
            entity_type="resume",
            entity_id=current_master.id,
            request_id=request_id,
            before_state=prior_before,
            after_state=_resume_audit_snapshot(current_master),
            extra_metadata={"reason": "replaced_by_new_master", "new_master_id": str(target.id)},
        )

    target.is_master = True
    target.archived_at = None
    await session.flush()

    await create_audit_log(
        session,
        actor=actor,
        action="resume.master_designated",
        entity_type="resume",
        entity_id=target.id,
        request_id=request_id,
        before_state=target_before,
        after_state=_resume_audit_snapshot(target),
        extra_metadata={"prior_master_resume_id": prior_master_id},
    )

    _logger.info(
        "resume.master_designated",
        extra={
            "context": {
                "resume_id": str(target.id),
                "candidate_id": str(candidate.id),
                "prior_master_resume_id": prior_master_id,
            }
        },
    )
    return ResumeSummaryResponse.model_validate(target)


async def archive_resume(
    session: AsyncSession,
    *,
    resume_id: uuid.UUID,
    actor: str,
    request_id: str | None,
) -> ResumeSummaryResponse:
    """Archive a non-master, non-deleted resume while preserving its stored file."""
    candidate = await get_active_candidate_profile(session)
    if candidate is None:
        raise NotFoundError(detail="Resume was not found.")

    target = await get_owned_resume(
        session,
        candidate_id=candidate.id,
        resume_id=resume_id,
        include_deleted=True,
    )
    if target is None:
        raise NotFoundError(detail="Resume was not found.")
    if target.deleted_at is not None:
        raise ConflictError(detail="Cannot archive a deleted resume.")
    if target.is_master:
        raise ConflictError(
            detail="Cannot archive active master resume; designate another master resume first."
        )

    before_state = _resume_audit_snapshot(target)
    if target.archived_at is None:
        target.archived_at = utc_now()
    await session.flush()

    await create_audit_log(
        session,
        actor=actor,
        action="resume.archived",
        entity_type="resume",
        entity_id=target.id,
        request_id=request_id,
        before_state=before_state,
        after_state=_resume_audit_snapshot(target),
    )

    _logger.info(
        "resume.archived",
        extra={
            "context": {
                "resume_id": str(target.id),
                "candidate_id": str(candidate.id),
            }
        },
    )
    return ResumeSummaryResponse.model_validate(target)


async def delete_resume(
    session: AsyncSession,
    *,
    settings: Settings,
    resume_id: uuid.UUID,
    actor: str,
    request_id: str | None,
) -> None:
    """Soft-delete a non-master resume and purge its unreferenced physical file."""
    candidate = await get_active_candidate_profile(session)
    if candidate is None:
        raise NotFoundError(detail="Resume was not found.")

    target = await get_owned_resume(
        session,
        candidate_id=candidate.id,
        resume_id=resume_id,
        include_deleted=False,
    )
    if target is None:
        raise NotFoundError(detail="Resume was not found.")
    if target.is_master:
        raise ConflictError(
            detail="Cannot delete active master resume; designate another master resume first."
        )

    before_state = _resume_audit_snapshot(target)
    now = utc_now()
    target.deleted_at = now

    is_referenced = await has_active_generated_document_references(session, resume_id=target.id)
    if not is_referenced:
        target.file_purged_at = now
        target.parsed_text = None
        target.parsed_payload = None

    await session.flush()
    await create_audit_log(
        session,
        actor=actor,
        action="resume.deleted",
        entity_type="resume",
        entity_id=target.id,
        request_id=request_id,
        before_state=before_state,
        after_state=_resume_audit_snapshot(target),
        extra_metadata={"file_purged": not is_referenced},
    )

    if not is_referenced:
        purge_private_resume_file(settings.storage_root, target.file_path)

    _logger.info(
        "resume.deleted",
        extra={
            "context": {
                "resume_id": str(target.id),
                "candidate_id": str(candidate.id),
                "file_purged": not is_referenced,
            }
        },
    )


async def prepare_resume_download(
    session: AsyncSession,
    *,
    settings: Settings,
    resume_id: uuid.UUID,
    actor: str,
    request_id: str | None,
) -> tuple[Path, str, str]:
    """Validate ownership/purge state and resolve private storage path for download."""
    candidate = await get_active_candidate_profile(session)
    if candidate is None:
        raise NotFoundError(detail="Resume was not found.")

    resume = await get_owned_resume(
        session,
        candidate_id=candidate.id,
        resume_id=resume_id,
        include_deleted=False,
    )
    if resume is None or resume.file_purged_at is not None:
        raise NotFoundError(detail="Resume file is unavailable or has been purged.")

    resolved_path = read_private_resume_file(settings.storage_root, resume.file_path)
    safe_filename = safe_ascii_content_disposition_filename(resume.original_filename)

    await create_audit_log(
        session,
        actor=actor,
        action="resume.downloaded",
        entity_type="resume",
        entity_id=resume.id,
        request_id=request_id,
        after_state=_resume_audit_snapshot(resume),
    )

    _logger.info(
        "resume.downloaded",
        extra={
            "context": {
                "resume_id": str(resume.id),
                "candidate_id": str(candidate.id),
                "mime_type": resume.mime_type,
            }
        },
    )
    return resolved_path, resume.mime_type, safe_filename
