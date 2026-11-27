"""Unit tests for security helpers: session tokens, URL schemes, and storage paths."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.core.config import Settings
from app.core.exceptions import ForbiddenError, ValidationAppError
from app.core.security import (
    create_session_token,
    resolve_safe_storage_path,
    validate_http_url,
    verify_login_credential,
    verify_session_token,
)


def test_session_token_roundtrip_and_tamper_rejection(test_settings: Settings) -> None:
    token, expires_at = create_session_token(test_settings)
    assert token.startswith("cp_")
    assert expires_at > datetime.now(UTC)

    verified = verify_session_token(token, test_settings)
    assert verified is not None
    assert verified[0] == "candidate"

    tampered = token[:-4] + "AAAA"
    assert verify_session_token(tampered, test_settings) is None
    assert verify_session_token(token.removeprefix("cp_"), test_settings) is None


def test_expired_session_token_is_rejected(
    test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    expired_settings = Settings(
        session_secret=test_settings.session_secret.get_secret_value(),
        session_ttl_hours=1,
    )
    token, _ = create_session_token(expired_settings)
    future_ts = (datetime.now(UTC) + timedelta(hours=2)).timestamp()
    monkeypatch.setattr("app.core.security.time.time", lambda: future_ts)
    assert verify_session_token(token, expired_settings) is None


def test_verify_login_credential(test_settings: Settings) -> None:
    assert verify_login_credential("test-passphrase-value", test_settings) is True
    assert verify_login_credential("test-bearer-token-value", test_settings) is True
    assert verify_login_credential("wrong-secret", test_settings) is False
    assert verify_login_credential("", test_settings) is False


@pytest.mark.parametrize(
    "valid_url",
    [
        "https://boards.greenhouse.io/acme/jobs/123",
        "http://localhost:8000/callback",
    ],
)
def test_validate_http_url_accepts_http_and_https(valid_url: str) -> None:
    assert validate_http_url(valid_url) == valid_url


@pytest.mark.parametrize(
    "unsafe_url",
    [
        "javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "file:///C:/Windows/win.ini",
        "ftp://example.com/resume.pdf",
        "https://",
        "   ",
        "https://example.com/path with spaces",
    ],
)
def test_validate_http_url_rejects_unsafe_schemes(unsafe_url: str) -> None:
    with pytest.raises(ValidationAppError):
        validate_http_url(unsafe_url)


def test_resolve_safe_storage_path_blocks_traversal(tmp_path: Path) -> None:
    storage_root = tmp_path / "storage"
    storage_root.mkdir()

    safe = resolve_safe_storage_path(storage_root, "resumes/master.pdf")
    assert safe == (storage_root / "resumes" / "master.pdf").resolve()

    with pytest.raises(ForbiddenError):
        resolve_safe_storage_path(storage_root, "../secrets.env")

    with pytest.raises(ForbiddenError):
        resolve_safe_storage_path(storage_root, str(tmp_path / "outside.pdf"))

    with pytest.raises(ForbiddenError):
        resolve_safe_storage_path(storage_root, "/rooted/file.pdf")

    with pytest.raises(ValidationAppError):
        resolve_safe_storage_path(storage_root, "bad\x00path.pdf")
