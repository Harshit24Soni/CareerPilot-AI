"""Structured request-aware logging with sensitive-field redaction."""

from __future__ import annotations

import contextvars
import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

request_id_ctx: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id", default=None
)

_SENSITIVE_KEY_FRAGMENTS: tuple[str, ...] = (
    "password",
    "passwd",
    "secret",
    "token",
    "passphrase",
    "api_key",
    "apikey",
    "authorization",
    "cookie",
    "database_url",
    "dsn",
)

_DSN_CREDENTIAL_PATTERN = re.compile(
    r"(postgres(?:ql)?(?:\+\w+)?://[^:/\s]+:)([^@\s]+)(@)",
    flags=re.IGNORECASE,
)


def sanitize_log_text(text: str) -> str:
    """Scrub embedded database credentials from log messages."""
    return _DSN_CREDENTIAL_PATTERN.sub(r"\1[REDACTED]\3", text)


def sanitize_log_data(value: Any) -> Any:
    """Recursively redact sensitive keys from dictionaries and lists before logging."""
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            key_lower = str(key).lower()
            if any(fragment in key_lower for fragment in _SENSITIVE_KEY_FRAGMENTS):
                sanitized[str(key)] = "[REDACTED]"
            else:
                sanitized[str(key)] = sanitize_log_data(item)
        return sanitized
    if isinstance(value, list):
        return [sanitize_log_data(item) for item in value]
    if isinstance(value, str):
        return sanitize_log_text(value)
    return value


class StructuredFormatter(logging.Formatter):
    """JSON structured formatter embedding UTC timestamp and request_id."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_ctx.get(),
            "message": sanitize_log_text(record.getMessage()),
        }
        extra_context = getattr(record, "context", None)
        if isinstance(extra_context, dict):
            payload["context"] = sanitize_log_data(extra_context)
        if record.exc_info:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure root and application loggers once with structured formatting."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredFormatter())

    app_logger = logging.getLogger("careerpilot")
    app_logger.setLevel(numeric_level)
    app_logger.handlers.clear()
    app_logger.addHandler(handler)
    app_logger.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger under `careerpilot`."""
    return logging.getLogger(f"careerpilot.{name}")
