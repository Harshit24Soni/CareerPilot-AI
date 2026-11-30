"""Unit tests for configuration, PostgreSQL URL normalization, and Supabase pooler rules."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import (
    Settings,
    extract_database_name,
    is_transaction_pooler_url,
    normalize_postgres_url,
)
from app.core.database import build_connect_args


def test_normalize_postgres_url_variants() -> None:
    assert (
        normalize_postgres_url("postgres://u:p@localhost:5432/careerpilot")
        == "postgresql+psycopg://u:p@localhost:5432/careerpilot"
    )
    assert (
        normalize_postgres_url("postgresql+asyncpg://u:p@db.host:6543/postgres?ssl=require")
        == "postgresql+psycopg://u:p@db.host:6543/postgres?sslmode=require"
    )
    assert (
        normalize_postgres_url("postgresql://u:p@db.host:5432/postgres?ssl=true")
        == "postgresql+psycopg://u:p@db.host:5432/postgres?sslmode=require"
    )


def test_normalize_postgres_url_rejects_invalid_scheme() -> None:
    with pytest.raises(ValueError, match="Unsupported database URL scheme"):
        normalize_postgres_url("sqlite:///local.db")


def test_supavisor_transaction_pooler_disables_prepared_statements() -> None:
    pooler_url = "postgresql+psycopg://u:p@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?sslmode=require"
    direct_url = "postgresql+psycopg://u:p@localhost:5433/careerpilot"

    assert is_transaction_pooler_url(pooler_url) is True
    assert is_transaction_pooler_url(direct_url) is False

    assert build_connect_args(pooler_url)["prepare_threshold"] is None
    assert "prepare_threshold" not in build_connect_args(direct_url)


def test_settings_allowed_origins_parsing_and_wildcard_rejection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    s = Settings(_env_file=None, allowed_origins="http://localhost:5173/, https://app.example.com/")
    assert s.allowed_origins == ["http://localhost:5173", "https://app.example.com"]

    with pytest.raises(ValidationError, match="Wildcard"):
        Settings(_env_file=None, allowed_origins="*")


def test_extract_database_name() -> None:
    url = "postgresql+psycopg://u:p@localhost:5433/careerpilot_test"
    assert extract_database_name(url) == "careerpilot_test"


@pytest.mark.parametrize("bad_secret", ["", "   ", "\t\n"])
def test_settings_rejects_empty_or_whitespace_secrets(
    bad_secret: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("API_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("SESSION_SECRET", raising=False)
    monkeypatch.delenv("AUTH_SECRET_KEY", raising=False)
    with pytest.raises(ValidationError, match="API_AUTH_TOKEN"):
        Settings(_env_file=None, api_auth_token=bad_secret)
    with pytest.raises(ValidationError, match="SESSION_SECRET"):
        Settings(_env_file=None, session_secret=bad_secret)


def test_settings_production_secret_requirements(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("API_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("SESSION_SECRET", raising=False)
    monkeypatch.delenv("AUTH_SECRET_KEY", raising=False)
    valid_secret = "a" * 32
    # Reject default dev secrets in production
    with pytest.raises(ValidationError, match="API_AUTH_TOKEN"):
        Settings(_env_file=None, app_env="production", session_secret=valid_secret)
    with pytest.raises(ValidationError, match="SESSION_SECRET"):
        Settings(_env_file=None, app_env="production", api_auth_token=valid_secret)

    # Reject short (< 32 chars) secrets in production
    with pytest.raises(ValidationError, match="API_AUTH_TOKEN"):
        Settings(
            _env_file=None,
            app_env="production",
            api_auth_token="too-short",
            session_secret=valid_secret,
        )
    with pytest.raises(ValidationError, match="SESSION_SECRET"):
        Settings(
            _env_file=None,
            app_env="production",
            api_auth_token=valid_secret,
            session_secret="too-short",
        )

    # Accept valid >= 32-char non-default secrets in production
    prod = Settings(
        _env_file=None,
        app_env="production",
        api_auth_token="prod-api-token-1234567890abcdefgh",
        session_secret="prod-session-sec-1234567890abcdef",
    )
    assert prod.is_production is True
    assert prod.enforce_all_reads is True
