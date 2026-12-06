"""Pydantic v2 request and response schemas for `/api/v1/candidate`."""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from app.core.exceptions import ValidationAppError
from app.core.security import validate_http_url
from app.modules.candidate.models import (
    AchievementCategory,
    AvailabilityWindowType,
    CandidateOrigin,
    EmploymentType,
    PpoPriority,
    SkillCategory,
    SkillProficiency,
    WorkplaceType,
)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class CandidateSection(StrEnum):
    """Child qualification/availability sections supporting CRUD and item verification."""

    AVAILABILITY = "availability"
    SKILLS = "skills"
    PROJECTS = "projects"
    EDUCATION = "education"
    EXPERIENCE = "experience"
    CERTIFICATIONS = "certifications"
    ACHIEVEMENTS = "achievements"


PreferredEmploymentType = Literal["INTERNSHIP", "FRESHER", "FULL_TIME", "CONTRACT", "OTHER"]


def normalize_skill_name(skill_name: str) -> str:
    """Return canonical lowercase whitespace-collapsed skill key for deduplication."""
    return " ".join(skill_name.strip().lower().split())


def _validate_optional_http_url(value: str | None, info: ValidationInfo) -> str | None:
    if value is None:
        return None
    try:
        return validate_http_url(value, field_name=info.field_name or "url")
    except ValidationAppError as exc:
        raise ValueError(exc.detail) from exc


def _strip_required_text(value: str, info: ValidationInfo) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{info.field_name or 'Field'} cannot be blank.")
    return stripped


def _strip_optional_required_text(value: str | None, info: ValidationInfo) -> str | None:
    if value is None:
        return None
    return _strip_required_text(value, info)


def _strip_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _normalize_str_list(values: list[str]) -> list[str]:
    return [item.strip() for item in values if item.strip()]


def _normalize_optional_str_list(values: list[str] | None) -> list[str] | None:
    if values is None:
        return None
    return _normalize_str_list(values)


def _validate_date_order(start: date | None, end: date | None, message: str) -> None:
    if start is not None and end is not None and end < start:
        raise ValueError(message)


def _reject_null_fields(model: BaseModel, non_null_fields: frozenset[str]) -> None:
    for field_name in non_null_fields:
        if field_name in model.model_fields_set and getattr(model, field_name) is None:
            raise ValueError(f"Field '{field_name}' cannot be null.")


class VerifyRequest(BaseModel):
    """Optional verification toggle payload for `/verify` endpoints."""

    model_config = ConfigDict(extra="forbid")

    is_verified: bool = True


class VerificationStatusResponse(BaseModel):
    """Canonical verification transition response (`API_DESIGN.md` §4.1)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None


class SectionVerificationCounts(BaseModel):
    """Counts of total, verified, and pending verification items for one section."""

    total: int = Field(ge=0)
    verified: int = Field(ge=0)
    pending_verification: int = Field(ge=0)


class CandidateSectionCounts(BaseModel):
    """Per-section verification breakdown across all 7 child candidate sections."""

    availability: SectionVerificationCounts
    skills: SectionVerificationCounts
    projects: SectionVerificationCounts
    education: SectionVerificationCounts
    experience: SectionVerificationCounts
    certifications: SectionVerificationCounts
    achievements: SectionVerificationCounts


def _default_preferred_employment_types() -> list[PreferredEmploymentType]:
    return ["INTERNSHIP", "FRESHER"]


class CandidatePreferencesUpsertRequest(BaseModel):
    """Create/update payload for 1:1 `candidate_preferences`."""

    model_config = ConfigDict(extra="forbid")

    target_roles: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    workplace_types: list[WorkplaceType] = Field(
        default_factory=lambda: [WorkplaceType.REMOTE, WorkplaceType.HYBRID, WorkplaceType.ONSITE]
    )
    preferred_employment_types: list[PreferredEmploymentType] = Field(
        default_factory=_default_preferred_employment_types
    )
    ppo_priority: PpoPriority = PpoPriority.HIGH
    min_stipend_inr: int | None = Field(default=None, ge=0)
    min_salary_inr: int | None = Field(default=None, ge=0)
    preferred_start_from: date | None = Field(default_factory=lambda: date(2027, 1, 1))
    preferred_start_to: date | None = Field(default_factory=lambda: date(2027, 4, 30))
    willing_to_continue_beyond_april: bool = True
    willing_to_relocate: bool = True
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("target_roles", "preferred_locations")
    @classmethod
    def _clean_string_lists(cls, value: list[str]) -> list[str]:
        return _normalize_str_list(value)

    @field_validator("notes")
    @classmethod
    def _clean_notes(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @model_validator(mode="after")
    def _check_window(self) -> CandidatePreferencesUpsertRequest:
        _validate_date_order(
            self.preferred_start_from,
            self.preferred_start_to,
            "preferred_start_to must be on or after preferred_start_from.",
        )
        return self


class CandidatePreferencesResponse(BaseModel):
    """Serialized 1:1 `candidate_preferences` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    target_roles: list[str]
    preferred_locations: list[str]
    workplace_types: list[str]
    preferred_employment_types: list[str]
    ppo_priority: PpoPriority
    min_stipend_inr: int | None
    min_salary_inr: int | None
    preferred_start_from: date | None
    preferred_start_to: date | None
    willing_to_continue_beyond_april: bool
    willing_to_relocate: bool
    notes: str | None
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CandidateProfileUpsertRequest(BaseModel):
    """Create/update payload for active `candidate_profiles`."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=50)
    current_city: str | None = Field(default=None, max_length=120)
    current_state: str | None = Field(default=None, max_length=120)
    country: str = Field(default="India", min_length=1, max_length=120)
    headline: str | None = Field(default=None, max_length=300)
    summary: str | None = Field(default=None, max_length=5000)
    github_url: str | None = None
    portfolio_url: str | None = None
    linkedin_url: str | None = None

    @field_validator("full_name", "country")
    @classmethod
    def _clean_required(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        candidate = value.strip()
        if not candidate or not _EMAIL_RE.match(candidate):
            raise ValueError("Invalid email address format.")
        return candidate

    @field_validator("phone", "current_city", "current_state", "headline", "summary")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("github_url", "portfolio_url", "linkedin_url")
    @classmethod
    def _validate_urls(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _validate_optional_http_url(value, info)


class CandidateProfileResponse(BaseModel):
    """Master candidate profile response including preferences, counts, and completeness."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str | None
    phone: str | None
    current_city: str | None
    current_state: str | None
    country: str
    headline: str | None
    summary: str | None
    github_url: str | None
    portfolio_url: str | None
    linkedin_url: str | None
    is_active: bool
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    created_at: datetime
    updated_at: datetime
    preferences: CandidatePreferencesResponse | None = None
    section_counts: CandidateSectionCounts
    completeness_score: float = Field(ge=0.0, le=100.0)


class CandidateAvailabilityCreateRequest(BaseModel):
    """Create payload for `candidate_availability`."""

    model_config = ConfigDict(extra="forbid")

    window_type: AvailabilityWindowType
    label: str = Field(min_length=1, max_length=200)
    start_date: date
    end_date: date | None = None
    is_available: bool = True
    exam_name: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("label")
    @classmethod
    def _clean_label(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)

    @field_validator("exam_name", "notes")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @model_validator(mode="after")
    def _check_dates(self) -> CandidateAvailabilityCreateRequest:
        _validate_date_order(
            self.start_date,
            self.end_date,
            "end_date must be on or after start_date.",
        )
        return self


class CandidateAvailabilityUpdateRequest(BaseModel):
    """Partial update payload for `candidate_availability`."""

    model_config = ConfigDict(extra="forbid")

    window_type: AvailabilityWindowType | None = None
    label: str | None = Field(default=None, min_length=1, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    is_available: bool | None = None
    exam_name: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("label")
    @classmethod
    def _clean_label(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _strip_optional_required_text(value, info)

    @field_validator("exam_name", "notes")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @model_validator(mode="after")
    def _validate_patch(self) -> CandidateAvailabilityUpdateRequest:
        _reject_null_fields(
            self,
            frozenset({"window_type", "label", "start_date", "is_available"}),
        )
        _validate_date_order(
            self.start_date,
            self.end_date,
            "end_date must be on or after start_date.",
        )
        return self


class CandidateAvailabilityResponse(BaseModel):
    """Serialized `candidate_availability` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    window_type: AvailabilityWindowType
    label: str
    start_date: date
    end_date: date | None
    is_available: bool
    exam_name: str | None
    notes: str | None
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CandidateSkillCreateRequest(BaseModel):
    """Create payload for `candidate_skills`."""

    model_config = ConfigDict(extra="forbid")

    skill_name: str = Field(min_length=1, max_length=120)
    category: SkillCategory = SkillCategory.TECHNICAL
    proficiency: SkillProficiency = SkillProficiency.INTERMEDIATE
    years_experience: Decimal | None = Field(default=None, ge=0, le=99)
    is_primary: bool = False

    @field_validator("skill_name")
    @classmethod
    def _clean_name(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)


class CandidateSkillUpdateRequest(BaseModel):
    """Partial update payload for `candidate_skills`."""

    model_config = ConfigDict(extra="forbid")

    skill_name: str | None = Field(default=None, min_length=1, max_length=120)
    category: SkillCategory | None = None
    proficiency: SkillProficiency | None = None
    years_experience: Decimal | None = Field(default=None, ge=0, le=99)
    is_primary: bool | None = None

    @field_validator("skill_name")
    @classmethod
    def _clean_name(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _strip_optional_required_text(value, info)

    @model_validator(mode="after")
    def _validate_patch(self) -> CandidateSkillUpdateRequest:
        _reject_null_fields(
            self,
            frozenset({"skill_name", "category", "proficiency", "is_primary"}),
        )
        return self


class CandidateSkillResponse(BaseModel):
    """Serialized `candidate_skills` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    skill_name: str
    normalized_name: str
    category: SkillCategory
    proficiency: SkillProficiency
    years_experience: Decimal | None
    is_primary: bool
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    source_resume_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class CandidateProjectCreateRequest(BaseModel):
    """Create payload for `candidate_projects`."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    role: str | None = Field(default=None, max_length=150)
    tech_stack: list[str] = Field(default_factory=list)
    description: str = Field(min_length=1, max_length=5000)
    highlights: list[str] = Field(default_factory=list)
    repo_url: str | None = None
    live_url: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False

    @field_validator("title", "description")
    @classmethod
    def _clean_required(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)

    @field_validator("role")
    @classmethod
    def _clean_role(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("tech_stack", "highlights")
    @classmethod
    def _clean_lists(cls, value: list[str]) -> list[str]:
        return _normalize_str_list(value)

    @field_validator("repo_url", "live_url")
    @classmethod
    def _validate_urls(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _validate_optional_http_url(value, info)

    @model_validator(mode="after")
    def _check_dates(self) -> CandidateProjectCreateRequest:
        _validate_date_order(
            self.start_date,
            self.end_date,
            "end_date must be on or after start_date.",
        )
        return self


class CandidateProjectUpdateRequest(BaseModel):
    """Partial update payload for `candidate_projects`."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    role: str | None = Field(default=None, max_length=150)
    tech_stack: list[str] | None = None
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    highlights: list[str] | None = None
    repo_url: str | None = None
    live_url: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None

    @field_validator("title", "description")
    @classmethod
    def _clean_required(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _strip_optional_required_text(value, info)

    @field_validator("role")
    @classmethod
    def _clean_role(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("tech_stack", "highlights")
    @classmethod
    def _clean_lists(cls, value: list[str] | None) -> list[str] | None:
        return _normalize_optional_str_list(value)

    @field_validator("repo_url", "live_url")
    @classmethod
    def _validate_urls(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _validate_optional_http_url(value, info)

    @model_validator(mode="after")
    def _validate_patch(self) -> CandidateProjectUpdateRequest:
        _reject_null_fields(
            self,
            frozenset({"title", "tech_stack", "description", "highlights", "is_current"}),
        )
        _validate_date_order(
            self.start_date,
            self.end_date,
            "end_date must be on or after start_date.",
        )
        return self


class CandidateProjectResponse(BaseModel):
    """Serialized `candidate_projects` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    title: str
    role: str | None
    tech_stack: list[str]
    description: str
    highlights: list[str]
    repo_url: str | None
    live_url: str | None
    start_date: date | None
    end_date: date | None
    is_current: bool
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    source_resume_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class CandidateEducationCreateRequest(BaseModel):
    """Create payload for `candidate_education`."""

    model_config = ConfigDict(extra="forbid")

    degree: str = Field(min_length=1, max_length=200)
    field_of_study: str | None = Field(default=None, max_length=200)
    institution: str = Field(min_length=1, max_length=200)
    batch_label: str | None = Field(default=None, max_length=50)
    start_date: date | None = None
    graduation_date: date | None = None
    expected_graduation_month: int | None = Field(default=None, ge=1, le=12)
    expected_graduation_year: int | None = Field(default=None, ge=1950, le=2100)
    is_current: bool = True
    cgpa: Decimal | None = Field(default=None, ge=0, le=10)
    percentage: Decimal | None = Field(default=None, ge=0, le=100)
    active_backlogs: int | None = Field(default=None, ge=0)

    @field_validator("degree", "institution")
    @classmethod
    def _clean_required(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)

    @field_validator("field_of_study", "batch_label")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @model_validator(mode="after")
    def _check_dates(self) -> CandidateEducationCreateRequest:
        _validate_date_order(
            self.start_date,
            self.graduation_date,
            "graduation_date must be on or after start_date.",
        )
        return self


class CandidateEducationUpdateRequest(BaseModel):
    """Partial update payload for `candidate_education`."""

    model_config = ConfigDict(extra="forbid")

    degree: str | None = Field(default=None, min_length=1, max_length=200)
    field_of_study: str | None = Field(default=None, max_length=200)
    institution: str | None = Field(default=None, min_length=1, max_length=200)
    batch_label: str | None = Field(default=None, max_length=50)
    start_date: date | None = None
    graduation_date: date | None = None
    expected_graduation_month: int | None = Field(default=None, ge=1, le=12)
    expected_graduation_year: int | None = Field(default=None, ge=1950, le=2100)
    is_current: bool | None = None
    cgpa: Decimal | None = Field(default=None, ge=0, le=10)
    percentage: Decimal | None = Field(default=None, ge=0, le=100)
    active_backlogs: int | None = Field(default=None, ge=0)

    @field_validator("degree", "institution")
    @classmethod
    def _clean_required(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _strip_optional_required_text(value, info)

    @field_validator("field_of_study", "batch_label")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @model_validator(mode="after")
    def _validate_patch(self) -> CandidateEducationUpdateRequest:
        _reject_null_fields(self, frozenset({"degree", "institution", "is_current"}))
        _validate_date_order(
            self.start_date,
            self.graduation_date,
            "graduation_date must be on or after start_date.",
        )
        return self


class CandidateEducationResponse(BaseModel):
    """Serialized `candidate_education` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    degree: str
    field_of_study: str | None
    institution: str
    batch_label: str | None
    start_date: date | None
    graduation_date: date | None
    expected_graduation_month: int | None
    expected_graduation_year: int | None
    is_current: bool
    cgpa: Decimal | None
    percentage: Decimal | None
    active_backlogs: int | None
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    source_resume_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class CandidateExperienceCreateRequest(BaseModel):
    """Create payload for `candidate_experience`."""

    model_config = ConfigDict(extra="forbid")

    company_name: str = Field(min_length=1, max_length=200)
    role_title: str = Field(min_length=1, max_length=200)
    employment_type: EmploymentType = EmploymentType.INTERNSHIP
    location: str | None = Field(default=None, max_length=200)
    workplace_type: WorkplaceType = WorkplaceType.UNSPECIFIED
    start_date: date
    end_date: date | None = None
    is_current: bool = False
    description: str | None = Field(default=None, max_length=5000)
    highlights: list[str] = Field(default_factory=list)

    @field_validator("company_name", "role_title")
    @classmethod
    def _clean_required(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)

    @field_validator("location", "description")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("highlights")
    @classmethod
    def _clean_highlights(cls, value: list[str]) -> list[str]:
        return _normalize_str_list(value)

    @model_validator(mode="after")
    def _check_dates(self) -> CandidateExperienceCreateRequest:
        _validate_date_order(
            self.start_date,
            self.end_date,
            "end_date must be on or after start_date.",
        )
        return self


class CandidateExperienceUpdateRequest(BaseModel):
    """Partial update payload for `candidate_experience`."""

    model_config = ConfigDict(extra="forbid")

    company_name: str | None = Field(default=None, min_length=1, max_length=200)
    role_title: str | None = Field(default=None, min_length=1, max_length=200)
    employment_type: EmploymentType | None = None
    location: str | None = Field(default=None, max_length=200)
    workplace_type: WorkplaceType | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None
    description: str | None = Field(default=None, max_length=5000)
    highlights: list[str] | None = None

    @field_validator("company_name", "role_title")
    @classmethod
    def _clean_required(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _strip_optional_required_text(value, info)

    @field_validator("location", "description")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("highlights")
    @classmethod
    def _clean_highlights(cls, value: list[str] | None) -> list[str] | None:
        return _normalize_optional_str_list(value)

    @model_validator(mode="after")
    def _validate_patch(self) -> CandidateExperienceUpdateRequest:
        _reject_null_fields(
            self,
            frozenset(
                {
                    "company_name",
                    "role_title",
                    "employment_type",
                    "workplace_type",
                    "start_date",
                    "is_current",
                    "highlights",
                }
            ),
        )
        _validate_date_order(
            self.start_date,
            self.end_date,
            "end_date must be on or after start_date.",
        )
        return self


class CandidateExperienceResponse(BaseModel):
    """Serialized `candidate_experience` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    company_name: str
    role_title: str
    employment_type: EmploymentType
    location: str | None
    workplace_type: WorkplaceType
    start_date: date
    end_date: date | None
    is_current: bool
    description: str | None
    highlights: list[str]
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    source_resume_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class CandidateCertificationCreateRequest(BaseModel):
    """Create payload for `candidate_certifications`."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    issuer: str = Field(min_length=1, max_length=200)
    credential_id: str | None = Field(default=None, max_length=200)
    credential_url: str | None = None
    issued_date: date | None = None
    expires_date: date | None = None

    @field_validator("name", "issuer")
    @classmethod
    def _clean_required(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)

    @field_validator("credential_id")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("credential_url")
    @classmethod
    def _validate_url(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _validate_optional_http_url(value, info)

    @model_validator(mode="after")
    def _check_dates(self) -> CandidateCertificationCreateRequest:
        _validate_date_order(
            self.issued_date,
            self.expires_date,
            "expires_date must be on or after issued_date.",
        )
        return self


class CandidateCertificationUpdateRequest(BaseModel):
    """Partial update payload for `candidate_certifications`."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    issuer: str | None = Field(default=None, min_length=1, max_length=200)
    credential_id: str | None = Field(default=None, max_length=200)
    credential_url: str | None = None
    issued_date: date | None = None
    expires_date: date | None = None

    @field_validator("name", "issuer")
    @classmethod
    def _clean_required(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _strip_optional_required_text(value, info)

    @field_validator("credential_id")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("credential_url")
    @classmethod
    def _validate_url(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _validate_optional_http_url(value, info)

    @model_validator(mode="after")
    def _validate_patch(self) -> CandidateCertificationUpdateRequest:
        _reject_null_fields(self, frozenset({"name", "issuer"}))
        _validate_date_order(
            self.issued_date,
            self.expires_date,
            "expires_date must be on or after issued_date.",
        )
        return self


class CandidateCertificationResponse(BaseModel):
    """Serialized `candidate_certifications` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    name: str
    issuer: str
    credential_id: str | None
    credential_url: str | None
    issued_date: date | None
    expires_date: date | None
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    source_resume_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class CandidateAchievementCreateRequest(BaseModel):
    """Create payload for `candidate_achievements` (ADR-007)."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    category: AchievementCategory = AchievementCategory.AWARD
    issuer: str | None = Field(default=None, max_length=200)
    achieved_date: date | None = None
    description: str | None = Field(default=None, max_length=2000)
    url: str | None = None

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str, info: ValidationInfo) -> str:
        return _strip_required_text(value, info)

    @field_validator("issuer", "description")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _validate_optional_http_url(value, info)


class CandidateAchievementUpdateRequest(BaseModel):
    """Partial update payload for `candidate_achievements` (ADR-007)."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    category: AchievementCategory | None = None
    issuer: str | None = Field(default=None, max_length=200)
    achieved_date: date | None = None
    description: str | None = Field(default=None, max_length=2000)
    url: str | None = None

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _strip_optional_required_text(value, info)

    @field_validator("issuer", "description")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str | None, info: ValidationInfo) -> str | None:
        return _validate_optional_http_url(value, info)

    @model_validator(mode="after")
    def _validate_patch(self) -> CandidateAchievementUpdateRequest:
        _reject_null_fields(self, frozenset({"title", "category"}))
        return self


class CandidateAchievementResponse(BaseModel):
    """Serialized `candidate_achievements` response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    title: str
    category: AchievementCategory
    issuer: str | None
    achieved_date: date | None
    description: str | None
    url: str | None
    origin: CandidateOrigin
    is_verified: bool
    verified_at: datetime | None
    source_resume_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
