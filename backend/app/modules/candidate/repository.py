"""Async SQLAlchemy 2.0 repository for Candidate domain and AuditLog persistence."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any, TypeVar

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.models_base import Base
from app.modules.audit.models import AuditLog
from app.modules.candidate.models import (
    CandidateAvailability,
    CandidateCertification,
    CandidateEducation,
    CandidateExperience,
    CandidatePreference,
    CandidateProfile,
    CandidateProject,
    CandidateSkill,
)
from app.modules.candidate.seed import seed_initial_candidate_profile

ModelT = TypeVar("ModelT", bound=Base)


class CandidateRepository:
    """Data-access layer strictly scoped to the active owned CandidateProfile."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_active_profile(self, *, load_relations: bool = False) -> CandidateProfile | None:
        """Fetch the single active candidate profile (`is_active = TRUE`), if present."""
        stmt = select(CandidateProfile).where(CandidateProfile.is_active.is_(True))
        if load_relations:
            stmt = stmt.options(
                selectinload(CandidateProfile.preferences),
                selectinload(CandidateProfile.availabilities),
                selectinload(CandidateProfile.skills),
                selectinload(CandidateProfile.projects),
                selectinload(CandidateProfile.educations),
                selectinload(CandidateProfile.experiences),
                selectinload(CandidateProfile.certifications),
                selectinload(CandidateProfile.achievements),
            )
        return (await self.session.scalars(stmt)).first()

    async def ensure_seeded_active_profile(self) -> CandidateProfile:
        """Idempotently ensure the initial baseline profile exists and reload relations."""
        await self.session.run_sync(seed_initial_candidate_profile)
        profile = await self.get_active_profile(load_relations=True)
        if profile is None:  # pragma: no cover - defensive invariant
            raise RuntimeError("Failed to seed or load active candidate profile.")
        return profile

    async def get_preferences(self, candidate_id: uuid.UUID) -> CandidatePreference | None:
        """Fetch 1:1 preferences strictly owned by `candidate_id`."""
        stmt = select(CandidatePreference).where(CandidatePreference.candidate_id == candidate_id)
        return (await self.session.scalars(stmt)).first()

    async def list_section_items(
        self,
        model_cls: type[ModelT],
        candidate_id: uuid.UUID,
        *,
        is_verified: bool | None = None,
        order_by: Sequence[ColumnElement[Any]] = (),
    ) -> list[ModelT]:
        """List section rows strictly scoped to `candidate_id`."""
        table = model_cls.__table__
        stmt = select(model_cls).where(table.c["candidate_id"] == candidate_id)
        if is_verified is not None:
            stmt = stmt.where(table.c["is_verified"].is_(is_verified))
        if order_by:
            stmt = stmt.order_by(*order_by)
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_section_item(
        self,
        model_cls: type[ModelT],
        candidate_id: uuid.UUID,
        item_id: uuid.UUID,
    ) -> ModelT | None:
        """Fetch one section row strictly owned by `candidate_id`."""
        table = model_cls.__table__
        stmt = select(model_cls).where(
            table.c["id"] == item_id,
            table.c["candidate_id"] == candidate_id,
        )
        return (await self.session.scalars(stmt)).first()

    async def skill_normalized_name_exists(
        self,
        candidate_id: uuid.UUID,
        normalized_name: str,
        *,
        exclude_id: uuid.UUID | None = None,
    ) -> bool:
        """Check whether `normalized_name` already exists for `candidate_id`."""
        stmt = select(CandidateSkill.id).where(
            CandidateSkill.candidate_id == candidate_id,
            CandidateSkill.normalized_name == normalized_name,
        )
        if exclude_id is not None:
            stmt = stmt.where(CandidateSkill.id != exclude_id)
        return (await self.session.scalar(stmt)) is not None

    def add(self, entity: ModelT) -> ModelT:
        """Stage a new ORM instance on the current session."""
        self.session.add(entity)
        return entity

    async def delete(self, entity: Base) -> None:
        """Delete an ORM instance from the current session."""
        await self.session.delete(entity)

    async def flush(self) -> None:
        """Flush staged mutations to PostgreSQL."""
        await self.session.flush()

    async def refresh(self, entity: Base) -> None:
        """Refresh server-generated fields (e.g. `updated_at`) from PostgreSQL."""
        await self.session.refresh(entity)

    def add_audit_log(
        self,
        *,
        actor: str,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID | None,
        request_id: str | None,
        before_state: dict[str, Any] | None,
        after_state: dict[str, Any] | None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditLog:
        """Append an immutable AuditLog entry to the current transaction."""
        entry = AuditLog(
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            request_id=request_id,
            before_state=before_state,
            after_state=after_state,
            extra_metadata=metadata or {},
        )
        self.session.add(entry)
        return entry


__all__ = [
    "CandidateAvailability",
    "CandidateCertification",
    "CandidateEducation",
    "CandidateExperience",
    "CandidatePreference",
    "CandidateProfile",
    "CandidateProject",
    "CandidateRepository",
    "CandidateSkill",
]
