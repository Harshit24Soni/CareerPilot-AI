"""Global Pytest configuration, `_test` DB guard, and outbound network guard."""

from __future__ import annotations

import asyncio
import os
import socket
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.core.config import Settings, extract_database_name


def _validate_test_db_name(url: str) -> None:
    db_name = extract_database_name(url)
    if not db_name.endswith("_test"):
        pytest.exit(
            f"Safety abort: TEST_DATABASE_URL database '{db_name}' must end with '_test'.",
            returncode=2,
        )


def pytest_configure(config: pytest.Config) -> None:
    """Enforce isolated `_test` database naming before any test executes."""
    raw_test_db = os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://careerpilot:careerpilot_dev_password@localhost:5433/careerpilot_test",
    )
    _validate_test_db_name(raw_test_db)


@pytest.fixture(scope="session")
def event_loop_policy() -> asyncio.AbstractEventLoopPolicy:
    """Use SelectorEventLoop on Windows so psycopg async connections run cleanly in pytest."""
    if sys.platform == "win32":
        return asyncio.WindowsSelectorEventLoopPolicy()
    return asyncio.get_event_loop_policy()


@pytest.fixture(autouse=True)
def block_external_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Block outbound network connections to non-loopback hosts during tests."""
    real_create_connection = socket.create_connection

    def guarded_create_connection(
        address: tuple[str, int],
        timeout: float | None = None,
        source_address: tuple[str, int] | None = None,
    ) -> socket.socket:
        host = str(address[0]).lower()
        if host in {"localhost", "127.0.0.1", "::1"}:
            return real_create_connection(address, timeout=timeout, source_address=source_address)
        raise RuntimeError(f"Outbound network connection blocked in tests: {host}")

    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Build deterministic isolated Settings for unit and API tests."""
    settings = Settings(
        app_env="test",
        debug=False,
        database_url=(
            "postgresql+psycopg://careerpilot:careerpilot_dev_password@localhost:5433/careerpilot_test"
        ),
        test_database_url=(
            "postgresql+psycopg://careerpilot:careerpilot_dev_password@localhost:5433/careerpilot_test"
        ),
        api_auth_token="test-bearer-token-value",
        session_secret="test-session-signing-secret-key",
        auth_passphrase="test-passphrase-value",
        allowed_origins=["http://localhost:5173", "https://careerpilot.vercel.app"],
        storage_root=tmp_path / "storage",
        enable_embedded_scheduler=False,
    )
    _validate_test_db_name(settings.test_database_url)
    return settings


@pytest.fixture
async def api_client(test_settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    """Async HTTP client bound to FastAPI ASGI app without external sockets."""
    from app.main import create_app

    application = create_app(test_settings)
    transport = httpx.ASGITransport(app=application)
    async with (
        application.router.lifespan_context(application),
        httpx.AsyncClient(transport=transport, base_url="http://testserver") as client,
    ):
        yield client


def assert_problem_detail(
    payload: dict[str, Any],
    *,
    expected_status: int,
    expected_slug: str | None = None,
) -> None:
    """Assert RFC 7807 ProblemDetail structure on error responses."""
    assert payload["status"] == expected_status
    assert isinstance(payload["type"], str)
    if expected_slug:
        assert payload["type"].endswith(f"/{expected_slug}")
    assert isinstance(payload["title"], str) and payload["title"]
    assert isinstance(payload["detail"], str) and payload["detail"]
    assert isinstance(payload["errors"], list)
    assert isinstance(payload["request_id"], str) and payload["request_id"]
