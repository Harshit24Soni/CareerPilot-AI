"""Domain business logic, provenance rules, completeness scoring, and audit logging."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from sqlalchemy import ColumnElement, asc, desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ErrorItem, NotFoundError, ValidationAppError
from app.core.logging import request_id_ctx
from app.core.models_base import Base, utc_now
from app.core.security import validate_http_url
from app.modules.candidate.models import (
    CandidateAchievement,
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
from app.modules.candidate.repository import CandidateRepository
from app.modules.candidate.schemas import (
    CandidatePreferencesResponse,
    CandidatePreferencesUpsertRequest,
    CandidateProfileResponse,
    CandidateProfileUpsertRequest,
    CandidateSection,
    CandidateSectionCounts,
    SectionVerificationCounts,
    VerificationStatusResponse,
    normalize_skill_name,
)

PROFILE_EDITABLE_FIELDS: tuple[str, ...] = (
    "full_name",
    "email",
    "phone",
    "current_city",
    "current_state",
    "country",
    "headline",
    "summary",
    "github_url",
    "portfolio_url",
    "linkedin_url",
)
PROFILE_PII_FIELDS: frozenset[str] = frozenset({"email", "phone"})
PROFILE_URL_FIELDS: tuple[str, ...] = ("github_url", "portfolio_url", "linkedin_url")

PREFERENCE_EDITABLE_FIELDS: tuple[str, ...] = (
    "target_roles",
    "preferred_locations",
    "workplace_types",
    "preferred_employment_types",
    "ppo_priority",
    "min_stipend_inr",
    "min_salary_inr",
    "preferred_start_from",
    "preferred_start_to",
    "willing_to_continue_beyond_april",
    "willing_to_relocate",
    "notes",
)


@dataclass(frozen=True)
class DateWindowRule:
    """Inclusive date-order rule validated on merged model state before DB flush."""

    start_field: str
    end_field: str
    message: str


@dataclass(frozen=True)
class SectionSpec:
    """Declarative metadata driving generic CRUD and verification for child sections."""

    model_cls: type[Base]
    entity_type: str
    action_prefix: str
    editable_fields: tuple[str, ...]
    url_fields: tuple[str, ...] = ()
    date_window: DateWindowRule | None = None
    order_by: tuple[ColumnElement[Any], ...] = ()


SECTION_SPECS: dict[CandidateSection, SectionSpec] = {
    CandidateSection.AVAILABILITY: SectionSpec(
        model_cls=CandidateAvailability,
        entity_type="candidate_availability",
        action_prefix="candidate.availability",
        editable_fields=(
            "window_type",
            "label",
            "start_date",
            "end_date",
            "is_available",
            "exam_name",
            "notes",
        ),
        date_window=DateWindowRule(
            start_field="start_date",
            end_field="end_date",
            message="end_date must be on or after start_date.",
        ),
        order_by=(asc(CandidateAvailability.start_date), asc(CandidateAvailability.created_at)),
    ),
    CandidateSection.SKILLS: SectionSpec(
        model_cls=CandidateSkill,
        entity_type="candidate_skill",
        action_prefix="candidate.skills",
        editable_fields=(
            "skill_name",
            "normalized_name",
            "category",
            "proficiency",
            "years_experience",
            "is_primary",
        ),
        order_by=(desc(CandidateSkill.is_primary), asc(CandidateSkill.skill_name)),
    ),
    CandidateSection.PROJECTS: SectionSpec(
        model_cls=CandidateProject,
        entity_type="candidate_project",
        action_prefix="candidate.projects",
        editable_fields=(
            "title",
            "role",
            "tech_stack",
            "description",
            "highlights",
            "repo_url",
            "live_url",
            "start_date",
            "end_date",
            "is_current",
        ),
        url_fields=("repo_url", "live_url"),
        date_window=DateWindowRule(
            start_field="start_date",
            end_field="end_date",
            message="end_date must be on or after start_date.",
        ),
        order_by=(desc(CandidateProject.is_current), asc(CandidateProject.created_at)),
    ),
    CandidateSection.EDUCATION: SectionSpec(
        model_cls=CandidateEducation,
        entity_type="candidate_education",
        action_prefix="candidate.education",
        editable_fields=(
            "degree",
            "field_of_study",
            "institution",
            "batch_label",
            "start_date",
            "graduation_date",
            "expected_graduation_month",
            "expected_graduation_year",
            "is_current",
            "cgpa",
            "percentage",
            "active_backlogs",
        ),
        date_window=DateWindowRule(
            start_field="start_date",
            end_field="graduation_date",
            message="graduation_date must be on or after start_date.",
        ),
        order_by=(desc(CandidateEducation.is_current), asc(CandidateEducation.created_at)),
    ),
    CandidateSection.EXPERIENCE: SectionSpec(
        model_cls=CandidateExperience,
        entity_type="candidate_experience",
        action_prefix="candidate.experience",
        editable_fields=(
            "company_name",
            "role_title",
            "employment_type",
            "location",
            "workplace_type",
            "start_date",
            "end_date",
            "is_current",
            "description",
            "highlights",
        ),
        date_window=DateWindowRule(
            start_field="start_date",
            end_field="end_date",
            message="end_date must be on or after start_date.",
        ),
        order_by=(desc(CandidateExperience.start_date), asc(CandidateExperience.created_at)),
    ),
    CandidateSection.CERTIFICATIONS: SectionSpec(
        model_cls=CandidateCertification,
        entity_type="candidate_certification",
        action_prefix="candidate.certifications",
        editable_fields=(
            "name",
            "issuer",
            "credential_id",
            "credential_url",
            "issued_date",
            "expires_date",
        ),
        url_fields=("credential_url",),
        date_window=DateWindowRule(
            start_field="issued_date",
            end_field="expires_date",
            message="expires_date must be on or after issued_date.",
        ),
        order_by=(desc(CandidateCertification.issued_date), asc(CandidateCertification.created_at)),
    ),
    CandidateSection.ACHIEVEMENTS: SectionSpec(
        model_cls=CandidateAchievement,
        entity_type="candidate_achievement",
        action_prefix="candidate.achievements",
        editable_fields=(
            "title",
            "category",
            "issuer",
            "achieved_date",
            "description",
            "url",
        ),
        url_fields=("url",),
        order_by=(desc(CandidateAchievement.achieved_date), asc(CandidateAchievement.created_at)),
    ),
}


def _unwrap_value(value: Any) -> Any:
    if isinstance(value, StrEnum):
        return value.value
    if isinstance(value, list):
        return [_unwrap_value(item) for item in value]
    return value


def _serialize_json_value(value: Any) -> Any:
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, StrEnum):
        return value.value
    if isinstance(value, list):
        return [_serialize_json_value(item) for item in value]
    return value


def sanitize_audit_snapshot(
    record: Any,
    *,
    fields: Sequence[str],
    pii_fields: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Create a JSON-safe audit snapshot masking sensitive PII while preserving provenance."""
    snapshot: dict[str, Any] = {}
    for field_name in fields:
        raw_val = getattr(record, field_name)
        if field_name in pii_fields:
            snapshot[field_name] = "[REDACTED]" if raw_val is not None else None
        else:
            snapshot[field_name] = _serialize_json_value(raw_val)

    for prov_field in ("origin", "is_verified", "verified_at"):
        snapshot[prov_field] = _serialize_json_value(getattr(record, prov_field))

    if hasattr(record, "source_resume_id"):
        snapshot["source_resume_id"] = _serialize_json_value(record.source_resume_id)
    return snapshot


def apply_content_mutation(
    record: Any,
    updates: dict[str, Any],
    *,
    editable_fields: Sequence[str],
) -> bool:
    """Apply content changes to a candidate record and enforce provenance reset rules.

    Returns ``True`` if at least one editable content field changed. When content
    changes, ``is_verified`` is reset to ``False`` and ``verified_at`` to ``None``;
    ``SYSTEM_SEEDED`` promotes to ``USER_ENTERED`` while ``source_resume_id`` and
    extracted/suggested origins remain intact.
    """
    changed = False
    for field_name in editable_fields:
        if field_name not in updates:
            continue
        new_value = _unwrap_value(updates[field_name])
        current_value = getattr(record, field_name)
        if current_value != new_value:
            setattr(record, field_name, new_value)
            changed = True

    if changed:
        record.is_verified = False
        record.verified_at = None
        if record.origin == CandidateOrigin.SYSTEM_SEEDED.value:
            record.origin = CandidateOrigin.USER_ENTERED.value
    return changed


def apply_verification_state(
    record: Any,
    *,
    is_verified: bool,
    verified_at: datetime | None = None,
) -> None:
    """Explicitly verify or unverify a record while preserving `origin` and `source_resume_id`."""
    if is_verified:
        record.is_verified = True
        record.verified_at = verified_at or utc_now()
    else:
        record.is_verified = False
        record.verified_at = None


def can_stage_import_overwrite(
    existing_record: Any | None,
    *,
    overwrite_unverified: bool,
) -> bool:
    """Return whether a staged resume import may touch `existing_record` (ADR-008)."""
    if existing_record is None:
        return True
    if bool(getattr(existing_record, "is_verified", False)):
        return False
    return overwrite_unverified


def _count_section(items: Sequence[Any]) -> SectionVerificationCounts:
    total = len(items)
    verified = sum(1 for item in items if bool(item.is_verified))
    return SectionVerificationCounts(
        total=total,
        verified=verified,
        pending_verification=total - verified,
    )


def compute_section_counts(profile: CandidateProfile) -> CandidateSectionCounts:
    """Compute per-section verification counts across all 7 child candidate sections."""
    return CandidateSectionCounts(
        availability=_count_section(profile.availabilities),
        skills=_count_section(profile.skills),
        projects=_count_section(profile.projects),
        education=_count_section(profile.educations),
        experience=_count_section(profile.experiences),
        certifications=_count_section(profile.certifications),
        achievements=_count_section(profile.achievements),
    )


def compute_completeness_score(profile: CandidateProfile) -> float:
    """Compute 0..100 profile completeness strictly from explicitly verified records."""
    score = 0.0

    if profile.is_verified:
        if profile.full_name and profile.country:
            score += 10.0
        if profile.email and (profile.phone or profile.current_city):
            score += 5.0
        if profile.github_url or profile.portfolio_url or profile.linkedin_url:
            score += 5.0

    prefs = profile.preferences
    if prefs is not None and prefs.is_verified:
        score += 10.0
        if prefs.target_roles and prefs.preferred_locations:
            score += 5.0

    if any(item.is_verified for item in profile.availabilities):
        score += 10.0
    if any(item.is_verified for item in profile.educations):
        score += 15.0

    verified_skills = sum(1 for item in profile.skills if item.is_verified)
    score += min(verified_skills, 5) * 3.0

    verified_projects = sum(1 for item in profile.projects if item.is_verified)
    score += min(verified_projects, 2) * 7.5

    if any(item.is_verified for item in profile.experiences):
        score += 4.0
    if any(item.is_verified for item in profile.certifications):
        score += 3.0
    if any(item.is_verified for item in profile.achievements):
        score += 3.0

    return round(min(score, 100.0), 2)


def _validate_url_fields(record: Any, url_fields: tuple[str, ...]) -> None:
    for field_name in url_fields:
        value = getattr(record, field_name, None)
        if value is not None:
            validated = validate_http_url(str(value), field_name=field_name)
            setattr(record, field_name, validated)


def _validate_date_window(record: Any, rule: DateWindowRule | None) -> None:
    if rule is None:
        return
    start_val: date | None = getattr(record, rule.start_field, None)
    end_val: date | None = getattr(record, rule.end_field, None)
    if start_val is not None and end_val is not None and end_val < start_val:
        raise ValidationAppError(
            detail=rule.message,
            errors=[
                ErrorItem(
                    field=f"body.{rule.end_field}",
                    code="invalid_date_range",
                    message=rule.message,
                )
            ],
        )


def _current_request_id() -> str | None:
    rid = request_id_ctx.get()
    return rid if rid else None


class CandidateService:
    """Service layer orchestrating candidate CRUD, verification, and audit logging."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = CandidateRepository(session)

    async def _require_active_profile(self, *, load_relations: bool = False) -> CandidateProfile:
        profile = await self.repo.get_active_profile(load_relations=load_relations)
        if profile is None:
            raise NotFoundError(detail="Active candidate profile was not found.")
        return profile

    def _build_profile_response(self, profile: CandidateProfile) -> CandidateProfileResponse:
        prefs_dto = (
            CandidatePreferencesResponse.model_validate(profile.preferences)
            if profile.preferences is not None
            else None
        )
        return CandidateProfileResponse(
            id=profile.id,
            full_name=profile.full_name,
            email=profile.email,
            phone=profile.phone,
            current_city=profile.current_city,
            current_state=profile.current_state,
            country=profile.country,
            headline=profile.headline,
            summary=profile.summary,
            github_url=profile.github_url,
            portfolio_url=profile.portfolio_url,
            linkedin_url=profile.linkedin_url,
            is_active=profile.is_active,
            origin=CandidateOrigin(profile.origin),
            is_verified=profile.is_verified,
            verified_at=profile.verified_at,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
            preferences=prefs_dto,
            section_counts=compute_section_counts(profile),
            completeness_score=compute_completeness_score(profile),
        )

    async def get_profile(self) -> CandidateProfileResponse:
        """Return active profile, idempotently seeding non-fabricated baseline if absent."""
        profile = await self.repo.ensure_seeded_active_profile()
        return self._build_profile_response(profile)

    async def upsert_profile(
        self,
        payload: CandidateProfileUpsertRequest,
        *,
        actor: str,
    ) -> CandidateProfileResponse:
        """Create or update the active candidate profile with provenance & audit logging."""
        updates = payload.model_dump()
        existing = await self.repo.get_active_profile(load_relations=True)

        if existing is None:
            profile = CandidateProfile(
                **updates,
                origin=CandidateOrigin.USER_ENTERED.value,
                is_verified=False,
                verified_at=None,
                is_active=True,
            )
            _validate_url_fields(profile, PROFILE_URL_FIELDS)
            self.repo.add(profile)
            await self._flush_or_conflict("A candidate profile with that email already exists.")
            await self.repo.refresh(profile)
            self.repo.add_audit_log(
                actor=actor,
                action="candidate.profile.created",
                entity_type="candidate_profile",
                entity_id=profile.id,
                request_id=_current_request_id(),
                before_state=None,
                after_state=sanitize_audit_snapshot(
                    profile, fields=PROFILE_EDITABLE_FIELDS, pii_fields=PROFILE_PII_FIELDS
                ),
                metadata={"candidate_id": str(profile.id)},
            )
            reloaded = await self._require_active_profile(load_relations=True)
            return self._build_profile_response(reloaded)

        before_state = sanitize_audit_snapshot(
            existing, fields=PROFILE_EDITABLE_FIELDS, pii_fields=PROFILE_PII_FIELDS
        )
        changed = apply_content_mutation(
            existing, updates, editable_fields=PROFILE_EDITABLE_FIELDS
        )
        _validate_url_fields(existing, PROFILE_URL_FIELDS)
        if changed:
            await self._flush_or_conflict("A candidate profile with that email already exists.")
            await self.repo.refresh(existing)
            after_state = sanitize_audit_snapshot(
                existing, fields=PROFILE_EDITABLE_FIELDS, pii_fields=PROFILE_PII_FIELDS
            )
            self.repo.add_audit_log(
                actor=actor,
                action="candidate.profile.updated",
                entity_type="candidate_profile",
                entity_id=existing.id,
                request_id=_current_request_id(),
                before_state=before_state,
                after_state=after_state,
                metadata={"candidate_id": str(existing.id)},
            )
        return self._build_profile_response(existing)

    async def verify_profile(
        self,
        *,
        is_verified: bool,
        actor: str,
    ) -> VerificationStatusResponse:
        """Explicitly verify or unverify the active candidate profile."""
        profile = await self._require_active_profile()
        before_state = sanitize_audit_snapshot(
            profile, fields=PROFILE_EDITABLE_FIELDS, pii_fields=PROFILE_PII_FIELDS
        )
        apply_verification_state(profile, is_verified=is_verified)
        await self.repo.flush()
        await self.repo.refresh(profile)
        after_state = sanitize_audit_snapshot(
            profile, fields=PROFILE_EDITABLE_FIELDS, pii_fields=PROFILE_PII_FIELDS
        )
        self.repo.add_audit_log(
            actor=actor,
            action="candidate.profile.verified" if is_verified else "candidate.profile.unverified",
            entity_type="candidate_profile",
            entity_id=profile.id,
            request_id=_current_request_id(),
            before_state=before_state,
            after_state=after_state,
            metadata={"candidate_id": str(profile.id)},
        )
        return VerificationStatusResponse.model_validate(profile)

    async def get_preferences(self) -> CandidatePreferencesResponse:
        """Return 1:1 preferences for the active candidate profile."""
        profile = await self._require_active_profile()
        prefs = await self.repo.get_preferences(profile.id)
        if prefs is None:
            raise NotFoundError(detail="Candidate preferences were not found.")
        return CandidatePreferencesResponse.model_validate(prefs)

    async def upsert_preferences(
        self,
        payload: CandidatePreferencesUpsertRequest,
        *,
        actor: str,
    ) -> CandidatePreferencesResponse:
        """Create or update 1:1 preferences for the active candidate profile."""
        profile = await self._require_active_profile()
        raw_updates = payload.model_dump()
        updates = {key: _unwrap_value(val) for key, val in raw_updates.items()}
        existing = await self.repo.get_preferences(profile.id)

        if existing is None:
            prefs = CandidatePreference(
                candidate_id=profile.id,
                **updates,
                origin=CandidateOrigin.USER_ENTERED.value,
                is_verified=False,
                verified_at=None,
            )
            _validate_date_window(
                prefs,
                DateWindowRule(
                    start_field="preferred_start_from",
                    end_field="preferred_start_to",
                    message="preferred_start_to must be on or after preferred_start_from.",
                ),
            )
            self.repo.add(prefs)
            await self.repo.flush()
            await self.repo.refresh(prefs)
            self.repo.add_audit_log(
                actor=actor,
                action="candidate.preferences.created",
                entity_type="candidate_preferences",
                entity_id=prefs.id,
                request_id=_current_request_id(),
                before_state=None,
                after_state=sanitize_audit_snapshot(prefs, fields=PREFERENCE_EDITABLE_FIELDS),
                metadata={"candidate_id": str(profile.id)},
            )
            return CandidatePreferencesResponse.model_validate(prefs)

        before_state = sanitize_audit_snapshot(existing, fields=PREFERENCE_EDITABLE_FIELDS)
        changed = apply_content_mutation(
            existing, updates, editable_fields=PREFERENCE_EDITABLE_FIELDS
        )
        _validate_date_window(
            existing,
            DateWindowRule(
                start_field="preferred_start_from",
                end_field="preferred_start_to",
                message="preferred_start_to must be on or after preferred_start_from.",
            ),
        )
        if changed:
            await self.repo.flush()
            await self.repo.refresh(existing)
            after_state = sanitize_audit_snapshot(existing, fields=PREFERENCE_EDITABLE_FIELDS)
            self.repo.add_audit_log(
                actor=actor,
                action="candidate.preferences.updated",
                entity_type="candidate_preferences",
                entity_id=existing.id,
                request_id=_current_request_id(),
                before_state=before_state,
                after_state=after_state,
                metadata={"candidate_id": str(profile.id)},
            )
        return CandidatePreferencesResponse.model_validate(existing)

    async def verify_preferences(
        self,
        *,
        is_verified: bool,
        actor: str,
    ) -> VerificationStatusResponse:
        """Explicitly verify or unverify 1:1 preferences for the active candidate."""
        profile = await self._require_active_profile()
        prefs = await self.repo.get_preferences(profile.id)
        if prefs is None:
            raise NotFoundError(detail="Candidate preferences were not found.")
        before_state = sanitize_audit_snapshot(prefs, fields=PREFERENCE_EDITABLE_FIELDS)
        apply_verification_state(prefs, is_verified=is_verified)
        await self.repo.flush()
        await self.repo.refresh(prefs)
        after_state = sanitize_audit_snapshot(prefs, fields=PREFERENCE_EDITABLE_FIELDS)
        self.repo.add_audit_log(
            actor=actor,
            action=(
                "candidate.preferences.verified"
                if is_verified
                else "candidate.preferences.unverified"
            ),
            entity_type="candidate_preferences",
            entity_id=prefs.id,
            request_id=_current_request_id(),
            before_state=before_state,
            after_state=after_state,
            metadata={"candidate_id": str(profile.id)},
        )
        return VerificationStatusResponse.model_validate(prefs)

    async def list_section(
        self,
        section: CandidateSection,
        *,
        is_verified: bool | None = None,
    ) -> list[Any]:
        """List all items in a candidate child section scoped to the active profile."""
        profile = await self._require_active_profile()
        spec = SECTION_SPECS[section]
        return await self.repo.list_section_items(
            spec.model_cls,
            profile.id,
            is_verified=is_verified,
            order_by=spec.order_by,
        )

    async def create_section_item(
        self,
        section: CandidateSection,
        updates: dict[str, Any],
        *,
        actor: str,
    ) -> Any:
        """Create a new unverified `USER_ENTERED` item in the given candidate section."""
        profile = await self._require_active_profile()
        spec = SECTION_SPECS[section]
        prepared = {key: _unwrap_value(val) for key, val in updates.items()}

        if section == CandidateSection.SKILLS:
            normalized = normalize_skill_name(str(prepared["skill_name"]))
            if await self.repo.skill_normalized_name_exists(profile.id, normalized):
                raise ConflictError(
                    detail=f"Skill '{prepared['skill_name']}' already exists for this candidate."
                )
            prepared["normalized_name"] = normalized

        item = spec.model_cls(
            candidate_id=profile.id,
            **prepared,
            origin=CandidateOrigin.USER_ENTERED.value,
            is_verified=False,
            verified_at=None,
        )
        _validate_url_fields(item, spec.url_fields)
        _validate_date_window(item, spec.date_window)

        self.repo.add(item)
        await self._flush_or_conflict("Duplicate candidate item conflicts with an existing record.")
        await self.repo.refresh(item)
        self.repo.add_audit_log(
            actor=actor,
            action=f"{spec.action_prefix}.created",
            entity_type=spec.entity_type,
            entity_id=getattr(item, "id", None),
            request_id=_current_request_id(),
            before_state=None,
            after_state=sanitize_audit_snapshot(item, fields=spec.editable_fields),
            metadata=self._item_audit_metadata(profile.id, item),
        )
        return item

    async def update_section_item(
        self,
        section: CandidateSection,
        item_id: uuid.UUID,
        updates: dict[str, Any],
        *,
        actor: str,
    ) -> Any:
        """Partially update an owned section item, resetting verification on content changes."""
        profile = await self._require_active_profile()
        spec = SECTION_SPECS[section]
        item = await self.repo.get_section_item(spec.model_cls, profile.id, item_id)
        if item is None:
            raise NotFoundError(detail=f"Candidate {section.value} item was not found.")

        prepared = {key: _unwrap_value(val) for key, val in updates.items()}
        if section == CandidateSection.SKILLS and "skill_name" in prepared:
            normalized = normalize_skill_name(str(prepared["skill_name"]))
            if await self.repo.skill_normalized_name_exists(
                profile.id, normalized, exclude_id=item_id
            ):
                raise ConflictError(
                    detail=f"Skill '{prepared['skill_name']}' already exists for this candidate."
                )
            prepared["normalized_name"] = normalized

        before_state = sanitize_audit_snapshot(item, fields=spec.editable_fields)
        changed = apply_content_mutation(item, prepared, editable_fields=spec.editable_fields)
        _validate_url_fields(item, spec.url_fields)
        _validate_date_window(item, spec.date_window)

        if changed:
            await self._flush_or_conflict(
                "Updated candidate item conflicts with an existing record."
            )
            await self.repo.refresh(item)
            after_state = sanitize_audit_snapshot(item, fields=spec.editable_fields)
            self.repo.add_audit_log(
                actor=actor,
                action=f"{spec.action_prefix}.updated",
                entity_type=spec.entity_type,
                entity_id=item_id,
                request_id=_current_request_id(),
                before_state=before_state,
                after_state=after_state,
                metadata=self._item_audit_metadata(profile.id, item),
            )
        return item

    async def delete_section_item(
        self,
        section: CandidateSection,
        item_id: uuid.UUID,
        *,
        actor: str,
    ) -> None:
        """Delete an owned section item and record its prior snapshot in `audit_logs`."""
        profile = await self._require_active_profile()
        spec = SECTION_SPECS[section]
        item = await self.repo.get_section_item(spec.model_cls, profile.id, item_id)
        if item is None:
            raise NotFoundError(detail=f"Candidate {section.value} item was not found.")

        before_state = sanitize_audit_snapshot(item, fields=spec.editable_fields)
        metadata = self._item_audit_metadata(profile.id, item)
        await self.repo.delete(item)
        await self.repo.flush()
        self.repo.add_audit_log(
            actor=actor,
            action=f"{spec.action_prefix}.deleted",
            entity_type=spec.entity_type,
            entity_id=item_id,
            request_id=_current_request_id(),
            before_state=before_state,
            after_state=None,
            metadata=metadata,
        )

    async def verify_section_item(
        self,
        section: CandidateSection,
        item_id: uuid.UUID,
        *,
        is_verified: bool,
        actor: str,
    ) -> VerificationStatusResponse:
        """Explicitly verify or unverify an owned section item while preserving provenance."""
        profile = await self._require_active_profile()
        spec = SECTION_SPECS[section]
        item = await self.repo.get_section_item(spec.model_cls, profile.id, item_id)
        if item is None:
            raise NotFoundError(detail=f"Candidate {section.value} item was not found.")

        before_state = sanitize_audit_snapshot(item, fields=spec.editable_fields)
        apply_verification_state(item, is_verified=is_verified)
        await self.repo.flush()
        await self.repo.refresh(item)
        after_state = sanitize_audit_snapshot(item, fields=spec.editable_fields)
        self.repo.add_audit_log(
            actor=actor,
            action=(
                f"{spec.action_prefix}.verified"
                if is_verified
                else f"{spec.action_prefix}.unverified"
            ),
            entity_type=spec.entity_type,
            entity_id=item_id,
            request_id=_current_request_id(),
            before_state=before_state,
            after_state=after_state,
            metadata=self._item_audit_metadata(profile.id, item),
        )
        return VerificationStatusResponse.model_validate(item)

    async def _flush_or_conflict(self, conflict_detail: str) -> None:
        try:
            await self.repo.flush()
        except IntegrityError as exc:
            await self.session.rollback()
            raise ConflictError(detail=conflict_detail) from exc

    @staticmethod
    def _item_audit_metadata(candidate_id: uuid.UUID, item: Any) -> dict[str, Any]:
        meta: dict[str, Any] = {"candidate_id": str(candidate_id)}
        source_resume_id = getattr(item, "source_resume_id", None)
        if source_resume_id is not None:
            meta["source_resume_id"] = str(source_resume_id)
        return meta
