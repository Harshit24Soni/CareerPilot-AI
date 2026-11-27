"""RFC 7807 ProblemDetail error envelopes and FastAPI exception handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import Settings, get_settings
from app.core.logging import get_logger, request_id_ctx

ERROR_BASE_URI = "https://careerpilot.local/errors"
PROBLEM_JSON_MEDIA_TYPE = "application/problem+json"

_logger = get_logger("exceptions")


class ErrorItem(BaseModel):
    """Field-level validation or domain error item inside `ProblemDetail.errors`."""

    field: str | None = None
    code: str
    message: str


class ProblemDetail(BaseModel):
    """Canonical RFC 7807 sanitized error payload."""

    type: str
    title: str
    status: int
    detail: str
    errors: list[ErrorItem] = Field(default_factory=list)
    request_id: str


class AppError(Exception):
    """Base domain/application exception mapped deterministically to RFC 7807."""

    def __init__(
        self,
        *,
        status_code: int,
        error_slug: str,
        title: str,
        detail: str,
        errors: list[ErrorItem] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.error_type = f"{ERROR_BASE_URI}/{error_slug}"
        self.title = title
        self.detail = detail
        self.errors = errors or []
        self.headers = headers


class UnauthorizedError(AppError):
    """401 Unauthorized error with Bearer challenge header."""

    def __init__(self, detail: str = "Authentication credentials were missing or invalid.") -> None:
        super().__init__(
            status_code=401,
            error_slug="unauthorized",
            title="Unauthorized",
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenError(AppError):
    """403 Forbidden error."""

    def __init__(self, detail: str = "You do not have permission to perform this action.") -> None:
        super().__init__(
            status_code=403,
            error_slug="forbidden",
            title="Forbidden",
            detail=detail,
        )


class NotFoundError(AppError):
    """404 Not Found error."""

    def __init__(self, detail: str = "Requested resource was not found.") -> None:
        super().__init__(
            status_code=404,
            error_slug="not-found",
            title="Not Found",
            detail=detail,
        )


class ConflictError(AppError):
    """409 Conflict error."""

    def __init__(self, detail: str = "Request conflicts with the current resource state.") -> None:
        super().__init__(
            status_code=409,
            error_slug="conflict",
            title="Conflict",
            detail=detail,
        )


class ApprovalRequiredError(AppError):
    """409 Conflict raised when an explicit human approval gate invariant is unmet."""

    def __init__(
        self,
        detail: str = "Explicit human approval with a matching snapshot hash is required.",
    ) -> None:
        super().__init__(
            status_code=409,
            error_slug="approval-required",
            title="Human Approval Required",
            detail=detail,
        )


class ValidationAppError(AppError):
    """422 Unprocessable Entity domain validation error."""

    def __init__(
        self,
        detail: str = "One or more request parameters failed validation.",
        errors: list[ErrorItem] | None = None,
    ) -> None:
        super().__init__(
            status_code=422,
            error_slug="validation-error",
            title="Validation Error",
            detail=detail,
            errors=errors,
        )


class ServiceUnavailableError(AppError):
    """503 Service Unavailable error."""

    def __init__(self, detail: str = "A required backend dependency is unavailable.") -> None:
        super().__init__(
            status_code=503,
            error_slug="service-unavailable",
            title="Service Unavailable",
            detail=detail,
        )


def _current_request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None) or request_id_ctx.get()
    if isinstance(rid, str) and rid:
        return rid
    return request.headers.get("X-Request-ID") or "req_unknown"


def _problem_response(
    *,
    status_code: int,
    error_type: str,
    title: str,
    detail: str,
    request_id: str,
    errors: list[ErrorItem] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = ProblemDetail(
        type=error_type,
        title=title,
        status=status_code,
        detail=detail,
        errors=errors or [],
        request_id=request_id,
    )
    merged_headers = dict(headers or {})
    merged_headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(mode="json"),
        media_type=PROBLEM_JSON_MEDIA_TYPE,
        headers=merged_headers,
    )


def _slug_for_status(status_code: int) -> tuple[str, str]:
    mapping = {
        400: ("bad-request", "Bad Request"),
        401: ("unauthorized", "Unauthorized"),
        403: ("forbidden", "Forbidden"),
        404: ("not-found", "Not Found"),
        405: ("method-not-allowed", "Method Not Allowed"),
        409: ("conflict", "Conflict"),
        422: ("validation-error", "Validation Error"),
        429: ("rate-limited", "Too Many Requests"),
        500: ("internal-error", "Internal Server Error"),
        503: ("service-unavailable", "Service Unavailable"),
    }
    return mapping.get(status_code, (f"http-{status_code}", "HTTP Error"))


def register_exception_handlers(app: FastAPI, settings: Settings | None = None) -> None:
    """Attach global RFC 7807 exception handlers to the FastAPI app."""
    runtime_settings = settings or get_settings()

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return _problem_response(
            status_code=exc.status_code,
            error_type=exc.error_type,
            title=exc.title,
            detail=exc.detail,
            errors=exc.errors,
            request_id=_current_request_id(request),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        items: list[ErrorItem] = []
        for raw_err in exc.errors():
            loc_parts = [str(part) for part in raw_err.get("loc", ())]
            items.append(
                ErrorItem(
                    field=".".join(loc_parts) if loc_parts else None,
                    code=str(raw_err.get("type", "validation_error")),
                    message=str(raw_err.get("msg", "Invalid value")),
                )
            )
        return _problem_response(
            status_code=422,
            error_type=f"{ERROR_BASE_URI}/validation-error",
            title="Validation Error",
            detail="One or more request fields failed validation.",
            errors=items,
            request_id=_current_request_id(request),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        slug, title = _slug_for_status(exc.status_code)
        detail = str(exc.detail) if exc.detail else title
        if exc.status_code >= 500 and not runtime_settings.debug:
            detail = "An unexpected internal server error occurred."
        headers: dict[str, str] | None = None
        if exc.headers:
            headers = {str(k): str(v) for k, v in exc.headers.items()}
        return _problem_response(
            status_code=exc.status_code,
            error_type=f"{ERROR_BASE_URI}/{slug}",
            title=title,
            detail=detail,
            request_id=_current_request_id(request),
            headers=headers,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        request_id = _current_request_id(request)
        _logger.error(
            "Unhandled server exception",
            exc_info=exc,
            extra={"context": {"path": request.url.path, "method": request.method}},
        )
        detail = (
            f"Unhandled {exc.__class__.__name__}"
            if runtime_settings.debug
            else "An unexpected internal server error occurred."
        )
        return _problem_response(
            status_code=500,
            error_type=f"{ERROR_BASE_URI}/internal-error",
            title="Internal Server Error",
            detail=detail,
            request_id=request_id,
        )


def serialize_exception_for_test(exc: Exception, debug: bool = False) -> dict[str, Any]:
    """Helper to verify sanitized error details independently."""
    return {
        "detail": (
            f"Unhandled {exc.__class__.__name__}"
            if debug
            else "An unexpected internal server error occurred."
        )
    }
