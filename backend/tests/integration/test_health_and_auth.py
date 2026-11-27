"""Integration tests for `/api/v1/health*`, `/api/v1/auth/*`, protected routes, and CORS/PNA."""

from __future__ import annotations

import httpx
import pytest

from app.core.config import Settings
from tests.conftest import assert_problem_detail


@pytest.mark.integration
@pytest.mark.asyncio
async def test_health_liveness_returns_200(api_client: httpx.AsyncClient) -> None:
    resp = await api_client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "careerpilot-api"
    assert data["environment"] == "test"
    assert "x-request-id" in resp.headers


@pytest.mark.integration
@pytest.mark.asyncio
async def test_health_ready_returns_200_when_db_ok(
    api_client: httpx.AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def mock_db_ok(*, timeout_seconds: float | None = None) -> tuple[bool, float, str | None]:
        return True, 1.5, None

    monkeypatch.setattr("app.core.health_router.check_db_health", mock_db_ok)
    resp = await api_client.get("/api/v1/health/ready")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ready"
    assert data["checks"]["database"] == {"status": "ok", "latency_ms": 1.5, "detail": None}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_health_ready_returns_503_sanitized_when_db_fails(
    api_client: httpx.AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def mock_db_fail(
        *, timeout_seconds: float | None = None
    ) -> tuple[bool, float, str | None]:
        return False, 12.0, "Database unavailable (OperationalError)."

    monkeypatch.setattr("app.core.health_router.check_db_health", mock_db_fail)
    resp = await api_client.get("/api/v1/health/ready")
    assert resp.status_code == 503
    data = resp.json()
    assert data["status"] == "degraded"
    assert data["checks"]["database"]["status"] == "error"
    assert "password" not in resp.text.lower()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_protected_settings_route_requires_auth_and_accepts_bearer(
    api_client: httpx.AsyncClient,
    test_settings: Settings,
) -> None:
    unauth = await api_client.get("/api/v1/settings")
    assert unauth.status_code == 401
    assert unauth.headers["www-authenticate"] == "Bearer"
    assert unauth.headers["content-type"].startswith("application/problem+json")
    assert_problem_detail(unauth.json(), expected_status=401, expected_slug="unauthorized")

    invalid = await api_client.get(
        "/api/v1/settings",
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert invalid.status_code == 401

    valid = await api_client.get(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {test_settings.api_auth_token.get_secret_value()}"},
    )
    assert valid.status_code == 200
    body = valid.json()
    assert pytest.approx(sum(body["scoring_weights"].values()), abs=1e-6) == 1.0
    assert "Bengaluru" in body["target_locations"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_auth_login_cookie_session_and_logout_lifecycle(
    api_client: httpx.AsyncClient,
) -> None:
    unauth_session = await api_client.get("/api/v1/auth/session")
    assert unauth_session.status_code == 200
    assert unauth_session.json()["authenticated"] is False

    bad_login = await api_client.post(
        "/api/v1/auth/login",
        json={"passphrase": "incorrect", "issue_cookie": True},
    )
    assert bad_login.status_code == 401
    assert_problem_detail(bad_login.json(), expected_status=401, expected_slug="unauthorized")

    login_resp = await api_client.post(
        "/api/v1/auth/login",
        json={"passphrase": "test-passphrase-value", "issue_cookie": True},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["authenticated"] is True
    assert login_data["actor"] == "candidate"
    assert login_data["access_token"].startswith("cp_")
    assert "cp_session" in api_client.cookies

    session_resp = await api_client.get("/api/v1/auth/session")
    assert session_resp.status_code == 200
    assert session_resp.json()["authenticated"] is True
    assert session_resp.json()["auth_mode"] == "cookie"

    protected_via_cookie = await api_client.get("/api/v1/settings")
    assert protected_via_cookie.status_code == 200

    logout_resp = await api_client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 200
    assert logout_resp.json()["authenticated"] is False

    after_logout = await api_client.get("/api/v1/settings")
    assert after_logout.status_code == 401


@pytest.mark.integration
@pytest.mark.asyncio
async def test_cors_and_chrome_pna_preflight_headers(api_client: httpx.AsyncClient) -> None:
    allowed_preflight = await api_client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://careerpilot.vercel.app",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Private-Network": "true",
        },
    )
    assert allowed_preflight.status_code == 200
    assert (
        allowed_preflight.headers.get("access-control-allow-origin")
        == "https://careerpilot.vercel.app"
    )
    assert allowed_preflight.headers.get("access-control-allow-credentials") == "true"
    assert allowed_preflight.headers.get("access-control-allow-private-network") == "true"

    disallowed_preflight = await api_client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Private-Network": "true",
        },
    )
    assert "access-control-allow-private-network" not in disallowed_preflight.headers
    assert "access-control-allow-origin" not in disallowed_preflight.headers
