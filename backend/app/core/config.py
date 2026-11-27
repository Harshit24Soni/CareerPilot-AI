"""Application configuration and PostgreSQL URL normalization."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal, Self
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_DEFAULT_API_AUTH_TOKEN = "local-dev-token-change-before-deploy"  # noqa: S105
_DEFAULT_SESSION_SECRET = "local-dev-session-secret-change-before-deploy"  # noqa: S105

DEFAULT_TARGET_LOCATIONS: list[str] = [
    "Bengaluru",
    "Pune",
    "Hyderabad",
    "Mumbai",
    "Delhi NCR",
    "Gurugram",
    "Noida",
    "Chennai",
    "Ahmedabad",
    "Indore",
    "Bhopal",
    "Jaipur",
    "Kolkata",
    "Remote India",
]

DEFAULT_TARGET_CATEGORIES: list[str] = [
    "Backend Developer",
    "Full Stack Developer",
    "Python Developer",
    "AI/ML Engineer",
    "Software Engineer",
    "Data Analyst",
]

DEFAULT_SCORING_WEIGHTS: dict[str, float] = {
    "technical_skill_alignment": 0.25,
    "project_relevance": 0.20,
    "education_eligibility": 0.15,
    "role_alignment": 0.10,
    "experience_alignment": 0.10,
    "ppo_conversion_potential": 0.10,
    "location_and_availability": 0.10,
}


def normalize_postgres_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs to `postgresql+psycopg://` with psycopg SSL params."""
    stripped = raw_url.strip()
    if not stripped:
        raise ValueError("Database URL must not be empty.")

    parts = urlsplit(stripped)
    scheme = parts.scheme.lower()
    if scheme in {"postgres", "postgresql", "postgresql+asyncpg", "postgresql+psycopg2"}:
        scheme = "postgresql+psycopg"
    elif scheme != "postgresql+psycopg":
        raise ValueError(f"Unsupported database URL scheme: {parts.scheme}")

    query_items = dict(parse_qsl(parts.query, keep_blank_values=True))
    if "ssl" in query_items:
        ssl_val = query_items.pop("ssl").lower()
        if "sslmode" not in query_items:
            query_items["sslmode"] = "require" if ssl_val in {"true", "1", "require"} else ssl_val

    normalized_query = urlencode(query_items)
    return urlunsplit((scheme, parts.netloc, parts.path, normalized_query, parts.fragment))


def is_transaction_pooler_url(url: str) -> bool:
    """Detect Supavisor/PgBouncer transaction pooler port (:6543)."""
    parts = urlsplit(url)
    try:
        return parts.port == 6543
    except ValueError:
        return False


def extract_database_name(url: str) -> str:
    """Return the database name from a PostgreSQL connection URL."""
    parts = urlsplit(url)
    return parts.path.lstrip("/").split("/")[0]


class Settings(BaseSettings):
    """Typed runtime configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    app_name: str = "careerpilot-api"
    app_version: str = "0.1.0"
    app_env: Literal["development", "test", "staging", "production"] = Field(
        default="development",
        validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT"),
    )
    debug: bool = False
    log_level: str = "INFO"

    database_url: str = (
        "postgresql+psycopg://careerpilot:careerpilot_dev_password@localhost:5433/careerpilot"
    )
    test_database_url: str = (
        "postgresql+psycopg://careerpilot:careerpilot_dev_password@localhost:5433/careerpilot_test"
    )
    alembic_database_url: str | None = None
    db_pool_size: int = Field(default=5, ge=1, le=20)
    db_max_overflow: int = Field(default=5, ge=0, le=20)
    db_health_timeout_seconds: float = Field(default=2.0, gt=0.1, le=30.0)

    api_auth_token: SecretStr = SecretStr(_DEFAULT_API_AUTH_TOKEN)
    session_secret: SecretStr = Field(
        default=SecretStr(_DEFAULT_SESSION_SECRET),
        validation_alias=AliasChoices("SESSION_SECRET", "AUTH_SECRET_KEY"),
    )
    auth_passphrase: SecretStr | None = None
    session_ttl_hours: int = Field(default=24, ge=1, le=720)
    auth_enforce_all_reads: bool | None = None

    allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )
    storage_root: Path = Path("storage")
    enable_embedded_scheduler: bool = True

    ollama_enabled: bool = False
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_timeout_seconds: int = Field(default=30, ge=1, le=300)

    gemini_api_key: SecretStr = SecretStr("")
    gemini_enabled: bool = False
    gemini_model: str = "gemini-2.0-flash"

    @field_validator("database_url", "test_database_url", mode="after")
    @classmethod
    def _normalize_required_db_url(cls, value: str) -> str:
        return normalize_postgres_url(value)

    @field_validator("alembic_database_url", mode="after")
    @classmethod
    def _normalize_optional_db_url(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return normalize_postgres_url(value)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _parse_allowed_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            origins = [item.strip().rstrip("/") for item in value.split(",") if item.strip()]
            return origins
        if isinstance(value, list):
            return [str(item).strip().rstrip("/") for item in value if str(item).strip()]
        raise ValueError("ALLOWED_ORIGINS must be a comma-separated string or list of origins.")

    @field_validator("allowed_origins", mode="after")
    @classmethod
    def _reject_wildcard_origin(cls, value: list[str]) -> list[str]:
        if "*" in value:
            raise ValueError(
                "Wildcard '*' is forbidden in ALLOWED_ORIGINS when credentials are used."
            )
        return value

    @model_validator(mode="after")
    def _validate_auth_secrets(self) -> Self:
        api_token = self.api_auth_token.get_secret_value()
        sess_secret = self.session_secret.get_secret_value()

        if not api_token.strip():
            raise ValueError("API_AUTH_TOKEN must not be empty or whitespace-only.")
        if not sess_secret.strip():
            raise ValueError("SESSION_SECRET must not be empty or whitespace-only.")

        if self.is_production:
            if api_token == _DEFAULT_API_AUTH_TOKEN or len(api_token) < 32:
                raise ValueError(
                    "In production, API_AUTH_TOKEN must not use the dev default and must be "
                    "at least 32 characters."
                )
            if sess_secret == _DEFAULT_SESSION_SECRET or len(sess_secret) < 32:
                raise ValueError(
                    "In production, SESSION_SECRET must not use the dev default and must be "
                    "at least 32 characters."
                )
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def enforce_all_reads(self) -> bool:
        if self.auth_enforce_all_reads is not None:
            return self.auth_enforce_all_reads
        return self.is_production

    @property
    def effective_database_url(self) -> str:
        return self.database_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings instance."""
    return Settings()
