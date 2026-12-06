"""Pydantic v2 request and response DTOs for `/api/v1/resumes`."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.resume.models import ResumeParseStatus, ResumeSectionType


class ResumeSectionResponse(BaseModel):
    """Extracted structural resume section (`resume_sections`)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    section_type: ResumeSectionType
    heading: str
    display_order: int
    raw_content: str
    structured_content: dict[str, Any] | list[Any] | None = None
    created_at: datetime
    updated_at: datetime


class ResumeSkillResponse(BaseModel):
    """Extracted resume skill token (`resume_skills`)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    skill_name: str
    normalized_name: str
    section_type: str | None = None
    confidence: Decimal
    created_at: datetime


class ResumeSummaryResponse(BaseModel):
    """Sanitized resume metadata summary (never exposes internal `file_path`)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    version_label: str
    original_filename: str
    file_hash: str
    file_size_bytes: int
    mime_type: str
    is_master: bool
    parse_status: ResumeParseStatus
    parse_error: str | None = None
    parsed_at: datetime | None = None
    archived_at: datetime | None = None
    file_purged_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ResumeDetailResponse(ResumeSummaryResponse):
    """Detailed resume view including baseline text, provenance metadata, sections, and skills."""

    parsed_text: str | None = None
    parsed_payload: dict[str, Any] | None = None
    sections: list[ResumeSectionResponse] = Field(default_factory=list)
    skills: list[ResumeSkillResponse] = Field(default_factory=list)


class SetMasterResumeRequest(BaseModel):
    """Explicit confirmation payload required by `POST /api/v1/resumes/{id}/set-master`."""

    model_config = ConfigDict(extra="forbid")

    confirm_master_designation: bool

    @field_validator("confirm_master_designation")
    @classmethod
    def _must_be_confirmed(cls, value: bool) -> bool:
        if not value:
            raise ValueError(
                "confirm_master_designation must be true to designate a master resume."
            )
        return value
