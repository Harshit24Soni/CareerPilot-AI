"""Pydantic v2 DTO schemas for Phase 0 Health, Auth, and Settings endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Liveness response for `GET /api/v1/health`."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealthCheck(BaseModel):
    status: Literal["ok", "error"]
    latency_ms: float
    detail: str | None = None


class SchedulerHealthCheck(BaseModel):
    status: Literal["ok", "disabled"]
    mode: str


class AiProviderHealthCheck(BaseModel):
    status: Literal["available", "unavailable"]
    provider: str


class ReadinessChecks(BaseModel):
    database: DatabaseHealthCheck
    scheduler: SchedulerHealthCheck
    ai_provider: AiProviderHealthCheck


class ReadinessResponse(BaseModel):
    """Readiness response for `GET /api/v1/health/ready`."""

    status: Literal["ready", "degraded"]
    checks: ReadinessChecks
    timestamp: datetime


class AuthLoginRequest(BaseModel):
    """Login request accepting `passphrase` or `token` per API_DESIGN.md §3.2."""

    passphrase: str | None = Field(default=None, min_length=1)
    token: str | None = Field(default=None, min_length=1)
    issue_cookie: bool = True


class AuthLoginResponse(BaseModel):
    authenticated: bool
    actor: str
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_at: datetime


class AuthLogoutResponse(BaseModel):
    authenticated: bool = False


class AuthSessionResponse(BaseModel):
    authenticated: bool
    actor: str | None = None
    auth_mode: Literal["bearer", "cookie"] | None = None
    expires_at: datetime | None = None


class SystemSettingsBundleResponse(BaseModel):
    """Default/persisted system settings bundle (`API_DESIGN.md` §4.11)."""

    scoring_weights: dict[str, float]
    target_locations: list[str]
    target_categories: list[str]
    scheduler_config: dict[str, Any]
    ai_provider_config: dict[str, Any]
