"""Single-user authentication, safe URL/path validation, CORS, and PNA middleware."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.config import Settings, get_settings
from app.core.exceptions import ErrorItem, ForbiddenError, UnauthorizedError, ValidationAppError
from app.core.logging import request_id_ctx

SESSION_COOKIE_NAME = "cp_session"  # noqa: S105
ACTOR_CANDIDATE = "candidate"
_CONTROL_CHARS_RE_SET = {chr(code) for code in range(0x00, 0x20)} | {"\x7f"}


@dataclass(frozen=True)
class AuthPrincipal:
    """Verified single-user identity extracted from Bearer token or signed cookie."""

    actor: str
    auth_mode: Literal["bearer", "cookie"]
    expires_at: datetime | None = None


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def _sign_payload(encoded_payload: str, secret: str) -> str:
    digest = hmac.new(
        secret.encode("utf-8"),
        encoded_payload.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return _b64url_encode(digest)


def create_session_token(
    settings: Settings, *, actor: str = ACTOR_CANDIDATE
) -> tuple[str, datetime]:
    """Create an HMAC-SHA256 signed session token and its UTC expiration timestamp."""
    now = datetime.now(UTC)
    expires_at = now + timedelta(hours=settings.session_ttl_hours)
    payload = {
        "sub": actor,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": secrets.token_hex(8),
    }
    encoded_payload = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signature = _sign_payload(encoded_payload, settings.session_secret.get_secret_value())
    return f"cp_{encoded_payload}.{signature}", expires_at


def verify_session_token(token: str, settings: Settings) -> tuple[str, datetime] | None:
    """Verify an HMAC-SHA256 signed session token; return `(actor, expires_at)` or `None`."""
    if not token.startswith("cp_"):
        return None
    raw = token.removeprefix("cp_")
    if "." not in raw:
        return None
    encoded_payload, provided_sig = raw.split(".", 1)
    if not encoded_payload or not provided_sig:
        return None

    expected_sig = _sign_payload(encoded_payload, settings.session_secret.get_secret_value())
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None

    try:
        payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
    except Exception:
        return None

    if not isinstance(payload, dict):
        return None
    sub = payload.get("sub")
    exp = payload.get("exp")
    if not isinstance(sub, str) or not isinstance(exp, int):
        return None
    if exp <= int(time.time()):
        return None
    return sub, datetime.fromtimestamp(exp, tz=UTC)


def verify_login_credential(secret_input: str, settings: Settings) -> bool:
    """Verify login passphrase or token in constant time."""
    if not secret_input:
        return False
    matches_api_token = hmac.compare_digest(
        secret_input, settings.api_auth_token.get_secret_value()
    )
    if settings.auth_passphrase is not None:
        passphrase = settings.auth_passphrase.get_secret_value()
        if passphrase and hmac.compare_digest(secret_input, passphrase):
            return True
    return matches_api_token


def authenticate_request(request: Request, settings: Settings) -> AuthPrincipal | None:
    """Extract and verify Bearer token or signed `cp_session` cookie."""
    auth_header = request.headers.get("Authorization")
    if auth_header:
        scheme, _, token = auth_header.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            return None
        candidate_token = token.strip()
        if hmac.compare_digest(candidate_token, settings.api_auth_token.get_secret_value()):
            return AuthPrincipal(actor=ACTOR_CANDIDATE, auth_mode="bearer", expires_at=None)
        verified = verify_session_token(candidate_token, settings)
        if verified is not None:
            actor, expires_at = verified
            return AuthPrincipal(actor=actor, auth_mode="bearer", expires_at=expires_at)
        return None

    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        verified = verify_session_token(cookie_token, settings)
        if verified is not None:
            actor, expires_at = verified
            return AuthPrincipal(actor=actor, auth_mode="cookie", expires_at=expires_at)
    return None


def require_auth(
    request: Request,
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> AuthPrincipal:
    """Enforce single-user authentication (`401 Unauthorized` RFC 7807 on failure)."""
    principal = authenticate_request(request, settings)
    if principal is None:
        raise UnauthorizedError()
    return principal


def get_optional_auth(
    request: Request,
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> AuthPrincipal | None:
    """Return authenticated principal when valid credentials exist, else `None`."""
    return authenticate_request(request, settings)


def validate_http_url(url: str, *, field_name: str = "url") -> str:
    """Validate that a URL strictly uses `http://` or `https://` with no unsafe schemes."""
    candidate = url.strip()
    if not candidate:
        raise ValidationAppError(
            detail="URL cannot be empty.",
            errors=[
                ErrorItem(field=field_name, code="invalid_url", message="URL cannot be empty.")
            ],
        )
    has_bad_chars = any(ch in _CONTROL_CHARS_RE_SET for ch in candidate) or any(
        ch.isspace() for ch in candidate
    )
    if has_bad_chars:
        raise ValidationAppError(
            detail="URL contains invalid whitespace or control characters.",
            errors=[
                ErrorItem(
                    field=field_name,
                    code="invalid_url",
                    message="URL contains invalid whitespace or control characters.",
                )
            ],
        )
    parsed = urlsplit(candidate)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise ValidationAppError(
            detail="URL must use http:// or https:// with a valid host.",
            errors=[
                ErrorItem(
                    field=field_name,
                    code="unsafe_url_scheme",
                    message="Only http:// and https:// URLs with a valid host are allowed.",
                )
            ],
        )
    return candidate


def resolve_safe_storage_path(storage_root: Path, relative_path: str | Path) -> Path:
    """Resolve a path strictly within `storage_root`, rejecting traversal or absolute paths."""
    raw_str = str(relative_path)
    if not raw_str or "\x00" in raw_str:
        raise ValidationAppError(
            detail="Invalid storage file path.",
            errors=[ErrorItem(field="file_path", code="invalid_path", message="Invalid path.")],
        )
    rel = Path(raw_str)
    if rel.is_absolute() or bool(rel.drive) or bool(rel.root) or ".." in rel.parts:
        raise ForbiddenError(detail="Access outside configured storage root is forbidden.")

    root_resolved = storage_root.resolve()
    target_resolved = (root_resolved / rel).resolve()
    if not target_resolved.is_relative_to(root_resolved) or target_resolved == root_resolved:
        raise ForbiddenError(detail="Access outside configured storage root is forbidden.")
    return target_resolved


class RequestContextAndPNAMiddleware(BaseHTTPMiddleware):
    """Binds `X-Request-ID` and handles Chrome Private Network Access preflight headers."""

    def __init__(self, app: ASGIApp, *, allowed_origins: list[str]) -> None:
        super().__init__(app)
        self.allowed_origins = set(allowed_origins)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming_id = request.headers.get("X-Request-ID", "").strip()
        request_id = incoming_id if incoming_id else f"req_{uuid.uuid4().hex[:16]}"
        request.state.request_id = request_id
        token = request_id_ctx.set(request_id)
        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(token)

        response.headers["X-Request-ID"] = request_id
        if request.method == "OPTIONS":
            origin = (request.headers.get("origin") or "").rstrip("/")
            pna_requested = (
                request.headers.get("access-control-request-private-network", "").lower() == "true"
            )
            if pna_requested and origin in self.allowed_origins:
                response.headers["Access-Control-Allow-Private-Network"] = "true"
            elif (
                origin not in self.allowed_origins
                and "Access-Control-Allow-Private-Network" in response.headers
            ):
                del response.headers["Access-Control-Allow-Private-Network"]
        return response


def configure_cors_and_security_middleware(app: FastAPI, settings: Settings) -> None:
    """Register CORS and outermost Request-ID + Chrome PNA middleware."""
    # Added first so RequestContextAndPNAMiddleware (added second) wraps CORS preflight responses.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        allow_private_network=True,
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(
        RequestContextAndPNAMiddleware,
        allowed_origins=settings.allowed_origins,
    )
