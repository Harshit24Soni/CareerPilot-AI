"""Protected system settings endpoint (`/api/v1/settings`)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status

from app.core.config import (
    DEFAULT_SCORING_WEIGHTS,
    DEFAULT_TARGET_CATEGORIES,
    DEFAULT_TARGET_LOCATIONS,
    Settings,
    get_settings,
)
from app.core.schemas import SystemSettingsBundleResponse
from app.core.security import AuthPrincipal, require_auth

router = APIRouter(prefix="/settings", tags=["settings"])


def _build_default_settings_bundle(settings: Settings) -> SystemSettingsBundleResponse:
    scheduler_config: dict[str, Any] = {
        "enabled": settings.enable_embedded_scheduler,
        "mode": "APSCHEDULER" if settings.enable_embedded_scheduler else "EXTERNAL_CRON",
        "discovery_interval_minutes": 30,
    }
    ai_provider_config: dict[str, Any] = {
        "mode": "DETERMINISTIC_WITH_OLLAMA" if settings.ollama_enabled else "DETERMINISTIC_ONLY",
        "ollama_enabled": settings.ollama_enabled,
        "gemini_enabled": settings.gemini_enabled,
        "external_ai_consent": False,
        "max_daily_gemini_requests": 50,
    }
    return SystemSettingsBundleResponse(
        scoring_weights=dict(DEFAULT_SCORING_WEIGHTS),
        target_locations=list(DEFAULT_TARGET_LOCATIONS),
        target_categories=list(DEFAULT_TARGET_CATEGORIES),
        scheduler_config=scheduler_config,
        ai_provider_config=ai_provider_config,
    )


@router.get(
    "",
    response_model=SystemSettingsBundleResponse,
    status_code=status.HTTP_200_OK,
)
async def get_system_settings(
    _principal: AuthPrincipal = Depends(require_auth),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> SystemSettingsBundleResponse:
    """Return canonical settings bundle (protected by single-user authentication)."""
    return _build_default_settings_bundle(settings)
