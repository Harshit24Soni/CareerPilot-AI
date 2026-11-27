"""Liveness and readiness endpoints (`/api/v1/health`, `/api/v1/health/ready`)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Response, status

from app.core.config import Settings, get_settings
from app.core.database import check_db_health
from app.core.schemas import (
    AiProviderHealthCheck,
    DatabaseHealthCheck,
    HealthResponse,
    ReadinessChecks,
    ReadinessResponse,
    SchedulerHealthCheck,
)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse, status_code=status.HTTP_200_OK)
async def get_liveness(
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> HealthResponse:
    """Return immediate liveness status without external I/O."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(UTC),
    )


@router.get("/ready", response_model=ReadinessResponse)
async def get_readiness(
    response: Response,
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> ReadinessResponse:
    """Check PostgreSQL 18 connectivity, scheduler mode, and AI provider readiness."""
    db_ok, latency_ms, db_detail = await check_db_health(
        timeout_seconds=settings.db_health_timeout_seconds
    )
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    scheduler_status = "ok" if settings.enable_embedded_scheduler else "disabled"
    scheduler_mode = "APSCHEDULER" if settings.enable_embedded_scheduler else "EXTERNAL_CRON"

    if settings.ollama_enabled:
        ai_provider = "DETERMINISTIC_WITH_OLLAMA"
        ai_status = "unavailable"
    elif settings.gemini_enabled:
        ai_provider = "DETERMINISTIC_WITH_GEMINI"
        ai_status = "available" if settings.gemini_api_key.get_secret_value() else "unavailable"
    else:
        ai_provider = "DETERMINISTIC_ONLY"
        ai_status = "available"

    return ReadinessResponse(
        status="ready" if db_ok else "degraded",
        checks=ReadinessChecks(
            database=DatabaseHealthCheck(
                status="ok" if db_ok else "error",
                latency_ms=latency_ms,
                detail=db_detail,
            ),
            scheduler=SchedulerHealthCheck(
                status=scheduler_status,
                mode=scheduler_mode,
            ),
            ai_provider=AiProviderHealthCheck(
                status=ai_status,
                provider=ai_provider,
            ),
        ),
        timestamp=datetime.now(UTC),
    )
