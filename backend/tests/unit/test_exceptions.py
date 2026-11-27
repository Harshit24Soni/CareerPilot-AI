"""Unit tests for RFC 7807 ProblemDetail sanitization and log redaction."""

from __future__ import annotations

import httpx
import pytest
from fastapi import FastAPI

from app.core.config import Settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import sanitize_log_data, sanitize_log_text
from app.core.security import configure_cors_and_security_middleware
from tests.conftest import assert_problem_detail


def test_sanitize_log_data_masks_secrets_and_dsn_passwords() -> None:
    raw = {
        "api_auth_token": "super-secret-token",
        "nested": {"database_url": "postgresql+psycopg://user:pw123@host:5432/db", "safe": "ok"},
    }
    cleaned = sanitize_log_data(raw)
    assert cleaned["api_auth_token"] == "[REDACTED]"
    assert cleaned["nested"]["database_url"] == "[REDACTED]"
    assert cleaned["nested"]["safe"] == "ok"

    dsn_msg = "Failed connecting to postgresql+psycopg://careerpilot:secret_pw@localhost:5433/db"
    assert "secret_pw" not in sanitize_log_text(dsn_msg)
    assert "[REDACTED]" in sanitize_log_text(dsn_msg)


@pytest.mark.asyncio
async def test_unhandled_exception_masks_traceback_and_sql_when_debug_false(
    test_settings: Settings,
) -> None:
    mini_app = FastAPI()
    register_exception_handlers(mini_app, test_settings)
    configure_cors_and_security_middleware(mini_app, test_settings)

    @mini_app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("SELECT * FROM secret_table WHERE password='leaked_password'")

    transport = httpx.ASGITransport(app=mini_app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.get("/boom", headers={"X-Request-ID": "req_mask_check"})

    assert resp.status_code == 500
    assert resp.headers["content-type"].startswith("application/problem+json")
    assert resp.headers["x-request-id"] == "req_mask_check"
    body = resp.json()
    assert_problem_detail(body, expected_status=500, expected_slug="internal-error")
    assert "leaked_password" not in resp.text
    assert "SELECT" not in resp.text
    assert "RuntimeError" not in resp.text
    assert body["request_id"] == "req_mask_check"


@pytest.mark.asyncio
async def test_validation_error_returns_rfc7807_422(test_settings: Settings) -> None:
    mini_app = FastAPI()
    register_exception_handlers(mini_app, test_settings)

    @mini_app.get("/items/{item_id}")
    async def get_item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    transport = httpx.ASGITransport(app=mini_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.get("/items/not-an-int")

    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith("application/problem+json")
    body = resp.json()
    assert_problem_detail(body, expected_status=422, expected_slug="validation-error")
    assert len(body["errors"]) == 1
    assert body["errors"][0]["field"] == "path.item_id"
