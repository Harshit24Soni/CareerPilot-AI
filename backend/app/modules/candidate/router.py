"""Protected FastAPI endpoints for `/api/v1/candidate` (`API_DESIGN.md` §4.1)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenError
from app.core.security import ACTOR_CANDIDATE, AuthPrincipal, require_auth
from app.modules.candidate.schemas import (
    CandidateAchievementCreateRequest,
    CandidateAchievementResponse,
    CandidateAchievementUpdateRequest,
    CandidateAvailabilityCreateRequest,
    CandidateAvailabilityResponse,
    CandidateAvailabilityUpdateRequest,
    CandidateCertificationCreateRequest,
    CandidateCertificationResponse,
    CandidateCertificationUpdateRequest,
    CandidateEducationCreateRequest,
    CandidateEducationResponse,
    CandidateEducationUpdateRequest,
    CandidateExperienceCreateRequest,
    CandidateExperienceResponse,
    CandidateExperienceUpdateRequest,
    CandidatePreferencesResponse,
    CandidatePreferencesUpsertRequest,
    CandidateProfileResponse,
    CandidateProfileUpsertRequest,
    CandidateProjectCreateRequest,
    CandidateProjectResponse,
    CandidateProjectUpdateRequest,
    CandidateSection,
    CandidateSkillCreateRequest,
    CandidateSkillResponse,
    CandidateSkillUpdateRequest,
    VerificationStatusResponse,
    VerifyRequest,
)
from app.modules.candidate.service import CandidateService

router = APIRouter(prefix="/candidate", tags=["candidate"])


def require_candidate(
    principal: Annotated[AuthPrincipal, Depends(require_auth)],
) -> AuthPrincipal:
    """Enforce authenticated `candidate` actor on every `/api/v1/candidate/*` endpoint."""
    if principal.actor != ACTOR_CANDIDATE:
        raise ForbiddenError(detail="Candidate actor privileges are required.")
    return principal


def get_candidate_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CandidateService:
    """Provide request-scoped `CandidateService`."""
    return CandidateService(session)


CandidatePrincipal = Annotated[AuthPrincipal, Depends(require_candidate)]
ServiceDep = Annotated[CandidateService, Depends(get_candidate_service)]


@router.get("/profile", response_model=CandidateProfileResponse, status_code=status.HTTP_200_OK)
async def get_profile(
    _principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateProfileResponse:
    """Fetch master candidate profile, seeding non-fabricated baseline if absent."""
    return await service.get_profile()


@router.put("/profile", response_model=CandidateProfileResponse, status_code=status.HTTP_200_OK)
async def upsert_profile(
    payload: CandidateProfileUpsertRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateProfileResponse:
    """Create or update master candidate profile (resets verification on content edits)."""
    return await service.upsert_profile(payload, actor=principal.actor)


@router.post(
    "/profile/verify",
    response_model=VerificationStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def verify_profile(
    principal: CandidatePrincipal,
    service: ServiceDep,
    payload: Annotated[VerifyRequest | None, Body()] = None,
) -> VerificationStatusResponse:
    """Explicitly verify (or toggle verification of) the master candidate profile."""
    is_verified = payload.is_verified if payload is not None else True
    return await service.verify_profile(is_verified=is_verified, actor=principal.actor)


@router.post(
    "/profile/unverify",
    response_model=VerificationStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def unverify_profile(
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> VerificationStatusResponse:
    """Explicitly unverify the master candidate profile."""
    return await service.verify_profile(is_verified=False, actor=principal.actor)


@router.get(
    "/preferences",
    response_model=CandidatePreferencesResponse,
    status_code=status.HTTP_200_OK,
)
async def get_preferences(
    _principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidatePreferencesResponse:
    """Fetch 1:1 candidate role, location, PPO, and window preferences."""
    return await service.get_preferences()


@router.put(
    "/preferences",
    response_model=CandidatePreferencesResponse,
    status_code=status.HTTP_200_OK,
)
async def upsert_preferences(
    payload: CandidatePreferencesUpsertRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidatePreferencesResponse:
    """Create or update 1:1 candidate preferences (resets verification on content edits)."""
    return await service.upsert_preferences(payload, actor=principal.actor)


@router.post(
    "/preferences/verify",
    response_model=VerificationStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def verify_preferences(
    principal: CandidatePrincipal,
    service: ServiceDep,
    payload: Annotated[VerifyRequest | None, Body()] = None,
) -> VerificationStatusResponse:
    """Explicitly verify (or toggle verification of) candidate preferences."""
    is_verified = payload.is_verified if payload is not None else True
    return await service.verify_preferences(is_verified=is_verified, actor=principal.actor)


@router.post(
    "/preferences/unverify",
    response_model=VerificationStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def unverify_preferences(
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> VerificationStatusResponse:
    """Explicitly unverify candidate preferences."""
    return await service.verify_preferences(is_verified=False, actor=principal.actor)


# ---------------------------------------------------------------------------
# Availability
# ---------------------------------------------------------------------------


@router.get(
    "/availability",
    response_model=list[CandidateAvailabilityResponse],
    status_code=status.HTTP_200_OK,
)
async def list_availability(
    _principal: CandidatePrincipal,
    service: ServiceDep,
    is_verified: Annotated[bool | None, Query()] = None,
) -> list[CandidateAvailabilityResponse]:
    """List candidate availability and exam blackout windows."""
    items = await service.list_section(CandidateSection.AVAILABILITY, is_verified=is_verified)
    return [CandidateAvailabilityResponse.model_validate(item) for item in items]


@router.post(
    "/availability",
    response_model=CandidateAvailabilityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_availability(
    payload: CandidateAvailabilityCreateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateAvailabilityResponse:
    """Create an unverified `USER_ENTERED` availability or blackout window."""
    item = await service.create_section_item(
        CandidateSection.AVAILABILITY,
        payload.model_dump(),
        actor=principal.actor,
    )
    return CandidateAvailabilityResponse.model_validate(item)


@router.patch(
    "/availability/{item_id}",
    response_model=CandidateAvailabilityResponse,
    status_code=status.HTTP_200_OK,
)
async def update_availability(
    item_id: uuid.UUID,
    payload: CandidateAvailabilityUpdateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateAvailabilityResponse:
    """Update an owned availability window (resets verification on content edits)."""
    item = await service.update_section_item(
        CandidateSection.AVAILABILITY,
        item_id,
        payload.model_dump(exclude_unset=True),
        actor=principal.actor,
    )
    return CandidateAvailabilityResponse.model_validate(item)


@router.delete("/availability/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_availability(
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> Response:
    """Delete an owned availability window."""
    await service.delete_section_item(
        CandidateSection.AVAILABILITY, item_id, actor=principal.actor
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------


@router.get(
    "/skills",
    response_model=list[CandidateSkillResponse],
    status_code=status.HTTP_200_OK,
)
async def list_skills(
    _principal: CandidatePrincipal,
    service: ServiceDep,
    is_verified: Annotated[bool | None, Query()] = None,
) -> list[CandidateSkillResponse]:
    """List candidate skills."""
    items = await service.list_section(CandidateSection.SKILLS, is_verified=is_verified)
    return [CandidateSkillResponse.model_validate(item) for item in items]


@router.post(
    "/skills",
    response_model=CandidateSkillResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_skill(
    payload: CandidateSkillCreateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateSkillResponse:
    """Create a deduplicated unverified `USER_ENTERED` skill."""
    item = await service.create_section_item(
        CandidateSection.SKILLS,
        payload.model_dump(),
        actor=principal.actor,
    )
    return CandidateSkillResponse.model_validate(item)


@router.patch(
    "/skills/{item_id}",
    response_model=CandidateSkillResponse,
    status_code=status.HTTP_200_OK,
)
async def update_skill(
    item_id: uuid.UUID,
    payload: CandidateSkillUpdateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateSkillResponse:
    """Update an owned skill (resets verification on content edits)."""
    item = await service.update_section_item(
        CandidateSection.SKILLS,
        item_id,
        payload.model_dump(exclude_unset=True),
        actor=principal.actor,
    )
    return CandidateSkillResponse.model_validate(item)


@router.delete("/skills/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_skill(
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> Response:
    """Delete an owned skill."""
    await service.delete_section_item(CandidateSection.SKILLS, item_id, actor=principal.actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


@router.get(
    "/projects",
    response_model=list[CandidateProjectResponse],
    status_code=status.HTTP_200_OK,
)
async def list_projects(
    _principal: CandidatePrincipal,
    service: ServiceDep,
    is_verified: Annotated[bool | None, Query()] = None,
) -> list[CandidateProjectResponse]:
    """List candidate projects."""
    items = await service.list_section(CandidateSection.PROJECTS, is_verified=is_verified)
    return [CandidateProjectResponse.model_validate(item) for item in items]


@router.post(
    "/projects",
    response_model=CandidateProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    payload: CandidateProjectCreateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateProjectResponse:
    """Create an unverified `USER_ENTERED` project."""
    item = await service.create_section_item(
        CandidateSection.PROJECTS,
        payload.model_dump(),
        actor=principal.actor,
    )
    return CandidateProjectResponse.model_validate(item)


@router.patch(
    "/projects/{item_id}",
    response_model=CandidateProjectResponse,
    status_code=status.HTTP_200_OK,
)
async def update_project(
    item_id: uuid.UUID,
    payload: CandidateProjectUpdateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateProjectResponse:
    """Update an owned project (resets verification on content edits)."""
    item = await service.update_section_item(
        CandidateSection.PROJECTS,
        item_id,
        payload.model_dump(exclude_unset=True),
        actor=principal.actor,
    )
    return CandidateProjectResponse.model_validate(item)


@router.delete("/projects/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> Response:
    """Delete an owned project."""
    await service.delete_section_item(CandidateSection.PROJECTS, item_id, actor=principal.actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Education
# ---------------------------------------------------------------------------


@router.get(
    "/education",
    response_model=list[CandidateEducationResponse],
    status_code=status.HTTP_200_OK,
)
async def list_education(
    _principal: CandidatePrincipal,
    service: ServiceDep,
    is_verified: Annotated[bool | None, Query()] = None,
) -> list[CandidateEducationResponse]:
    """List candidate education records."""
    items = await service.list_section(CandidateSection.EDUCATION, is_verified=is_verified)
    return [CandidateEducationResponse.model_validate(item) for item in items]


@router.post(
    "/education",
    response_model=CandidateEducationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_education(
    payload: CandidateEducationCreateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateEducationResponse:
    """Create an unverified `USER_ENTERED` education record."""
    item = await service.create_section_item(
        CandidateSection.EDUCATION,
        payload.model_dump(),
        actor=principal.actor,
    )
    return CandidateEducationResponse.model_validate(item)


@router.patch(
    "/education/{item_id}",
    response_model=CandidateEducationResponse,
    status_code=status.HTTP_200_OK,
)
async def update_education(
    item_id: uuid.UUID,
    payload: CandidateEducationUpdateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateEducationResponse:
    """Update an owned education record (resets verification on content edits)."""
    item = await service.update_section_item(
        CandidateSection.EDUCATION,
        item_id,
        payload.model_dump(exclude_unset=True),
        actor=principal.actor,
    )
    return CandidateEducationResponse.model_validate(item)


@router.delete("/education/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_education(
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> Response:
    """Delete an owned education record."""
    await service.delete_section_item(CandidateSection.EDUCATION, item_id, actor=principal.actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Experience
# ---------------------------------------------------------------------------


@router.get(
    "/experience",
    response_model=list[CandidateExperienceResponse],
    status_code=status.HTTP_200_OK,
)
async def list_experience(
    _principal: CandidatePrincipal,
    service: ServiceDep,
    is_verified: Annotated[bool | None, Query()] = None,
) -> list[CandidateExperienceResponse]:
    """List candidate experience records."""
    items = await service.list_section(CandidateSection.EXPERIENCE, is_verified=is_verified)
    return [CandidateExperienceResponse.model_validate(item) for item in items]


@router.post(
    "/experience",
    response_model=CandidateExperienceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_experience(
    payload: CandidateExperienceCreateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateExperienceResponse:
    """Create an unverified `USER_ENTERED` experience record."""
    item = await service.create_section_item(
        CandidateSection.EXPERIENCE,
        payload.model_dump(),
        actor=principal.actor,
    )
    return CandidateExperienceResponse.model_validate(item)


@router.patch(
    "/experience/{item_id}",
    response_model=CandidateExperienceResponse,
    status_code=status.HTTP_200_OK,
)
async def update_experience(
    item_id: uuid.UUID,
    payload: CandidateExperienceUpdateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateExperienceResponse:
    """Update an owned experience record (resets verification on content edits)."""
    item = await service.update_section_item(
        CandidateSection.EXPERIENCE,
        item_id,
        payload.model_dump(exclude_unset=True),
        actor=principal.actor,
    )
    return CandidateExperienceResponse.model_validate(item)


@router.delete("/experience/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experience(
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> Response:
    """Delete an owned experience record."""
    await service.delete_section_item(CandidateSection.EXPERIENCE, item_id, actor=principal.actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Certifications
# ---------------------------------------------------------------------------


@router.get(
    "/certifications",
    response_model=list[CandidateCertificationResponse],
    status_code=status.HTTP_200_OK,
)
async def list_certifications(
    _principal: CandidatePrincipal,
    service: ServiceDep,
    is_verified: Annotated[bool | None, Query()] = None,
) -> list[CandidateCertificationResponse]:
    """List candidate certifications."""
    items = await service.list_section(CandidateSection.CERTIFICATIONS, is_verified=is_verified)
    return [CandidateCertificationResponse.model_validate(item) for item in items]


@router.post(
    "/certifications",
    response_model=CandidateCertificationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_certification(
    payload: CandidateCertificationCreateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateCertificationResponse:
    """Create an unverified `USER_ENTERED` certification."""
    item = await service.create_section_item(
        CandidateSection.CERTIFICATIONS,
        payload.model_dump(),
        actor=principal.actor,
    )
    return CandidateCertificationResponse.model_validate(item)


@router.patch(
    "/certifications/{item_id}",
    response_model=CandidateCertificationResponse,
    status_code=status.HTTP_200_OK,
)
async def update_certification(
    item_id: uuid.UUID,
    payload: CandidateCertificationUpdateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateCertificationResponse:
    """Update an owned certification (resets verification on content edits)."""
    item = await service.update_section_item(
        CandidateSection.CERTIFICATIONS,
        item_id,
        payload.model_dump(exclude_unset=True),
        actor=principal.actor,
    )
    return CandidateCertificationResponse.model_validate(item)


@router.delete("/certifications/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_certification(
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> Response:
    """Delete an owned certification."""
    await service.delete_section_item(
        CandidateSection.CERTIFICATIONS, item_id, actor=principal.actor
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Achievements (Normalized candidate_achievements table per ADR-007)
# ---------------------------------------------------------------------------


@router.get(
    "/achievements",
    response_model=list[CandidateAchievementResponse],
    status_code=status.HTTP_200_OK,
)
async def list_achievements(
    _principal: CandidatePrincipal,
    service: ServiceDep,
    is_verified: Annotated[bool | None, Query()] = None,
) -> list[CandidateAchievementResponse]:
    """List candidate achievements."""
    items = await service.list_section(CandidateSection.ACHIEVEMENTS, is_verified=is_verified)
    return [CandidateAchievementResponse.model_validate(item) for item in items]


@router.post(
    "/achievements",
    response_model=CandidateAchievementResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_achievement(
    payload: CandidateAchievementCreateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateAchievementResponse:
    """Create an unverified `USER_ENTERED` achievement."""
    item = await service.create_section_item(
        CandidateSection.ACHIEVEMENTS,
        payload.model_dump(),
        actor=principal.actor,
    )
    return CandidateAchievementResponse.model_validate(item)


@router.patch(
    "/achievements/{achievement_id}",
    response_model=CandidateAchievementResponse,
    status_code=status.HTTP_200_OK,
)
async def update_achievement(
    achievement_id: uuid.UUID,
    payload: CandidateAchievementUpdateRequest,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> CandidateAchievementResponse:
    """Update an owned achievement (resets verification on content edits)."""
    item = await service.update_section_item(
        CandidateSection.ACHIEVEMENTS,
        achievement_id,
        payload.model_dump(exclude_unset=True),
        actor=principal.actor,
    )
    return CandidateAchievementResponse.model_validate(item)


@router.delete("/achievements/{achievement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_achievement(
    achievement_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> Response:
    """Delete an owned achievement."""
    await service.delete_section_item(
        CandidateSection.ACHIEVEMENTS, achievement_id, actor=principal.actor
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Generic Section Item Verification / Unverification
# ---------------------------------------------------------------------------


@router.post(
    "/{section}/{item_id}/verify",
    response_model=VerificationStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def verify_section_item(
    section: CandidateSection,
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
    payload: Annotated[VerifyRequest | None, Body()] = None,
) -> VerificationStatusResponse:
    """Explicitly verify (or toggle verification of) an owned candidate section item."""
    is_verified = payload.is_verified if payload is not None else True
    return await service.verify_section_item(
        section, item_id, is_verified=is_verified, actor=principal.actor
    )


@router.post(
    "/{section}/{item_id}/unverify",
    response_model=VerificationStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def unverify_section_item(
    section: CandidateSection,
    item_id: uuid.UUID,
    principal: CandidatePrincipal,
    service: ServiceDep,
) -> VerificationStatusResponse:
    """Explicitly unverify an owned candidate section item."""
    return await service.verify_section_item(
        section, item_id, is_verified=False, actor=principal.actor
    )
