"""Protected FastAPI router for `/api/v1/resumes` upload, lifecycle, and download."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenError
from app.core.logging import request_id_ctx
from app.core.pagination import PaginatedResponse, PaginationParams
from app.core.security import ACTOR_CANDIDATE, AuthPrincipal, require_auth
from app.modules.resume import service
from app.modules.resume.schemas import (
    ResumeDetailResponse,
    ResumeSummaryResponse,
    SetMasterResumeRequest,
)

router = APIRouter(prefix="/resumes", tags=["resumes"])


def require_candidate_principal(
    principal: AuthPrincipal = Depends(require_auth),  # noqa: B008
) -> AuthPrincipal:
    """Enforce single-user candidate actor (`403` for non-candidate actors)."""
    if principal.actor != ACTOR_CANDIDATE:
        raise ForbiddenError(detail="Only the candidate actor may access resume resources.")
    return principal


def _extract_request_id(request: Request) -> str | None:
    rid = getattr(request.state, "request_id", None) or request_id_ctx.get()
    return rid if isinstance(rid, str) and rid else None


@router.post(
    "/upload",
    response_model=ResumeDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),  # noqa: B008
    version_label: str | None = Form(default=None),
    principal: AuthPrincipal = Depends(require_candidate_principal),  # noqa: B008
    session: AsyncSession = Depends(get_db),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> ResumeDetailResponse:
    """Upload a PDF/DOCX resume with strict size, container, and provenance checks."""
    return await service.upload_resume(
        session,
        settings=settings,
        actor=principal.actor,
        request_id=_extract_request_id(request),
        upload_file=file,
        version_label=version_label,
    )


@router.get(
    "",
    response_model=PaginatedResponse[ResumeSummaryResponse],
    status_code=status.HTTP_200_OK,
)
async def list_resumes(
    include_archived: bool = Query(default=False),
    pagination: PaginationParams = Depends(),  # noqa: B008
    _principal: AuthPrincipal = Depends(require_candidate_principal),  # noqa: B008
    session: AsyncSession = Depends(get_db),  # noqa: B008
) -> PaginatedResponse[ResumeSummaryResponse]:
    """List candidate-owned non-deleted resumes with allowlisted sorting."""
    return await service.list_resumes(
        session,
        include_archived=include_archived,
        pagination=pagination,
    )


@router.get(
    "/{resume_id}",
    response_model=ResumeDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_resume_detail(
    resume_id: uuid.UUID,
    _principal: AuthPrincipal = Depends(require_candidate_principal),  # noqa: B008
    session: AsyncSession = Depends(get_db),  # noqa: B008
) -> ResumeDetailResponse:
    """Retrieve a single candidate-owned resume with extracted sections and skills."""
    return await service.get_resume_detail(session, resume_id=resume_id)


@router.post(
    "/{resume_id}/set-master",
    response_model=ResumeSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def set_master_resume(
    resume_id: uuid.UUID,
    payload: SetMasterResumeRequest,
    request: Request,
    principal: AuthPrincipal = Depends(require_candidate_principal),  # noqa: B008
    session: AsyncSession = Depends(get_db),  # noqa: B008
) -> ResumeSummaryResponse:
    """Explicitly designate a resume as active master, archiving any prior master."""
    _ = payload.confirm_master_designation
    return await service.set_master_resume(
        session,
        resume_id=resume_id,
        actor=principal.actor,
        request_id=_extract_request_id(request),
    )


@router.post(
    "/{resume_id}/archive",
    response_model=ResumeSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def archive_resume(
    resume_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(require_candidate_principal),  # noqa: B008
    session: AsyncSession = Depends(get_db),  # noqa: B008
) -> ResumeSummaryResponse:
    """Archive a non-master, non-deleted resume while retaining its physical file."""
    return await service.archive_resume(
        session,
        resume_id=resume_id,
        actor=principal.actor,
        request_id=_extract_request_id(request),
    )


@router.delete(
    "/{resume_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_resume(
    resume_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(require_candidate_principal),  # noqa: B008
    session: AsyncSession = Depends(get_db),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> Response:
    """Soft-delete a non-master resume and purge its physical file if unreferenced."""
    await service.delete_resume(
        session,
        settings=settings,
        resume_id=resume_id,
        actor=principal.actor,
        request_id=_extract_request_id(request),
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{resume_id}/download",
    status_code=status.HTTP_200_OK,
)
async def download_resume(
    resume_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(require_candidate_principal),  # noqa: B008
    session: AsyncSession = Depends(get_db),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> FileResponse:
    """Stream an authenticated private resume download with strict security headers."""
    file_path, mime_type, safe_filename = await service.prepare_resume_download(
        session,
        settings=settings,
        resume_id=resume_id,
        actor=principal.actor,
        request_id=_extract_request_id(request),
    )
    return FileResponse(
        path=file_path,
        media_type=mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
