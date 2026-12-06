"""Async SQLAlchemy 2.0 data-access helpers for candidate-owned resumes."""

from __future__ import annotations

import uuid
from typing import Any, Literal

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, selectinload

from app.modules.audit.models import AuditLog
from app.modules.candidate.models import CandidateProfile
from app.modules.candidate.seed import seed_initial_candidate_profile
from app.modules.resume.models import GeneratedDocument, Resume, ResumeSection

ALLOWED_RESUME_SORT_COLUMNS: dict[str, InstrumentedAttribute[Any]] = {
    "created_at": Resume.created_at,
    "updated_at": Resume.updated_at,
    "version_label": Resume.version_label,
    "file_size_bytes": Resume.file_size_bytes,
}


async def get_active_candidate_profile(session: AsyncSession) -> CandidateProfile | None:
    """Return the active single-user candidate profile if present."""
    stmt = select(CandidateProfile).where(CandidateProfile.is_active.is_(True))
    return (await session.scalars(stmt)).first()


async def ensure_active_candidate_profile(session: AsyncSession) -> CandidateProfile:
    """Return the active candidate profile, seeding the baseline record if missing."""
    existing = await get_active_candidate_profile(session)
    if existing is not None:
        return existing
    return await session.run_sync(seed_initial_candidate_profile)


async def create_resume_with_sections(
    session: AsyncSession,
    *,
    resume: Resume,
    sections: list[ResumeSection],
) -> Resume:
    """Persist a new `Resume` row and its extracted `ResumeSection` rows."""
    session.add(resume)
    await session.flush()
    for section in sections:
        section.resume_id = resume.id
    if sections:
        session.add_all(sections)
        await session.flush()
    return resume


async def list_owned_resumes(
    session: AsyncSession,
    *,
    candidate_id: uuid.UUID,
    include_archived: bool,
    offset: int,
    limit: int,
    sort_by: str,
    sort_order: Literal["asc", "desc"],
) -> tuple[list[Resume], int]:
    """Return paginated candidate-owned non-deleted resumes and total matching count."""
    conditions: list[ColumnElement[bool]] = [
        Resume.candidate_id == candidate_id,
        Resume.deleted_at.is_(None),
    ]
    if not include_archived:
        conditions.append(Resume.archived_at.is_(None))

    total_stmt = select(func.count(Resume.id)).where(*conditions)
    total = int(await session.scalar(total_stmt) or 0)

    sort_col = ALLOWED_RESUME_SORT_COLUMNS[sort_by]
    order_expr = sort_col.asc() if sort_order == "asc" else sort_col.desc()

    items_stmt = (
        select(Resume)
        .where(*conditions)
        .order_by(order_expr, Resume.id.desc())
        .offset(offset)
        .limit(limit)
    )
    items = list((await session.scalars(items_stmt)).all())
    return items, total


async def get_owned_resume(
    session: AsyncSession,
    *,
    candidate_id: uuid.UUID,
    resume_id: uuid.UUID,
    include_deleted: bool = False,
    with_details: bool = False,
) -> Resume | None:
    """Fetch a resume strictly scoped to `candidate_id`."""
    stmt = select(Resume).where(
        Resume.id == resume_id,
        Resume.candidate_id == candidate_id,
    )
    if not include_deleted:
        stmt = stmt.where(Resume.deleted_at.is_(None))
    if with_details:
        stmt = stmt.options(
            selectinload(Resume.sections),
            selectinload(Resume.skills),
        )
    return (await session.scalars(stmt)).first()


async def get_active_master_resume(
    session: AsyncSession,
    *,
    candidate_id: uuid.UUID,
    for_update: bool = False,
) -> Resume | None:
    """Return the active non-archived, non-deleted master resume for `candidate_id`."""
    stmt = select(Resume).where(
        Resume.candidate_id == candidate_id,
        Resume.is_master.is_(True),
        Resume.archived_at.is_(None),
        Resume.deleted_at.is_(None),
    )
    if for_update:
        stmt = stmt.with_for_update()
    return (await session.scalars(stmt)).first()


async def has_active_generated_document_references(
    session: AsyncSession,
    *,
    resume_id: uuid.UUID,
) -> bool:
    """Return `True` if any non-deleted `GeneratedDocument` references `resume_id`."""
    stmt = (
        select(GeneratedDocument.id)
        .where(
            GeneratedDocument.source_resume_id == resume_id,
            GeneratedDocument.deleted_at.is_(None),
        )
        .limit(1)
    )
    return (await session.scalar(stmt)) is not None


async def create_audit_log(
    session: AsyncSession,
    *,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None,
    request_id: str | None,
    before_state: dict[str, Any] | None = None,
    after_state: dict[str, Any] | None = None,
    extra_metadata: dict[str, Any] | None = None,
) -> AuditLog:
    """Append an immutable sanitized audit log entry."""
    entry = AuditLog(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        request_id=request_id,
        before_state=before_state,
        after_state=after_state,
        extra_metadata=extra_metadata or {},
    )
    session.add(entry)
    await session.flush()
    return entry
