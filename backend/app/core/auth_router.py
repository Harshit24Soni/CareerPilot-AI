"""Single-user authentication endpoints (`/api/v1/auth`)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status

from app.core.config import Settings, get_settings
from app.core.exceptions import UnauthorizedError
from app.core.logging import get_logger
from app.core.schemas import (
    AuthLoginRequest,
    AuthLoginResponse,
    AuthLogoutResponse,
    AuthSessionResponse,
)
from app.core.security import (
    ACTOR_CANDIDATE,
    SESSION_COOKIE_NAME,
    AuthPrincipal,
    create_session_token,
    get_optional_auth,
    verify_login_credential,
)

router = APIRouter(prefix="/auth", tags=["auth"])
_logger = get_logger("auth")


@router.post("/login", response_model=AuthLoginResponse, status_code=status.HTTP_200_OK)
async def login(
    payload: AuthLoginRequest,
    response: Response,
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> AuthLoginResponse:
    """Authenticate single user via passphrase or API token and optionally set cookie."""
    credential = payload.passphrase or payload.token or ""
    if not verify_login_credential(credential, settings):
        _logger.warning("auth.login_failed")
        raise UnauthorizedError(detail="Invalid authentication credentials.")

    access_token, expires_at = create_session_token(settings, actor=ACTOR_CANDIDATE)
    if payload.issue_cookie:
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=access_token,
            max_age=settings.session_ttl_hours * 3600,
            httponly=True,
            samesite="lax",
            secure=settings.is_production,
            path="/",
        )

    _logger.info("auth.login_succeeded")
    return AuthLoginResponse(
        authenticated=True,
        actor=ACTOR_CANDIDATE,
        access_token=access_token,
        token_type="bearer",  # noqa: S106
        expires_at=expires_at,
    )


@router.post("/logout", response_model=AuthLogoutResponse, status_code=status.HTTP_200_OK)
async def logout(
    response: Response,
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> AuthLogoutResponse:
    """Clear the signed `cp_session` HTTP-only cookie."""
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        path="/",
    )
    return AuthLogoutResponse(authenticated=False)


@router.get("/session", response_model=AuthSessionResponse, status_code=status.HTTP_200_OK)
async def get_session(
    principal: AuthPrincipal | None = Depends(get_optional_auth),  # noqa: B008
) -> AuthSessionResponse:
    """Inspect current authentication state without failing unauthenticated callers."""
    if principal is None:
        return AuthSessionResponse(authenticated=False)
    return AuthSessionResponse(
        authenticated=True,
        actor=principal.actor,
        auth_mode=principal.auth_mode,
        expires_at=principal.expires_at,
    )
