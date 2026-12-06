"""FastAPI application factory, lifespan hooks, middleware, and `/api/v1` routing."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.core.auth_router import router as auth_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager, set_db_manager
from app.core.exceptions import register_exception_handlers
from app.core.health_router import router as health_router
from app.core.logging import configure_logging, get_logger
from app.core.security import configure_cors_and_security_middleware
from app.core.settings_router import router as settings_router
from app.modules.candidate.router import router as candidate_router
from app.modules.resume.router import router as resume_router

_logger = get_logger("main")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the CareerPilot AI FastAPI application."""
    runtime_settings = settings or get_settings()
    configure_logging(runtime_settings.log_level)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        db_manager = DatabaseManager(runtime_settings)
        set_db_manager(db_manager)
        application.state.settings = runtime_settings
        application.state.db_manager = db_manager
        _logger.info(
            "CareerPilot API starting",
            extra={"context": {"environment": runtime_settings.app_env}},
        )
        try:
            yield
        finally:
            await db_manager.dispose()
            set_db_manager(None)
            _logger.info("CareerPilot API stopped")

    application = FastAPI(
        title="CareerPilot AI API",
        version=runtime_settings.app_version,
        docs_url="/docs" if not runtime_settings.is_production else None,
        redoc_url="/redoc" if not runtime_settings.is_production else None,
        lifespan=lifespan,
    )
    application.dependency_overrides[get_settings] = lambda: runtime_settings

    register_exception_handlers(application, runtime_settings)
    configure_cors_and_security_middleware(application, runtime_settings)

    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(health_router)
    api_v1.include_router(auth_router)
    api_v1.include_router(settings_router)
    api_v1.include_router(candidate_router)
    api_v1.include_router(resume_router)
    application.include_router(api_v1)

    return application


app = create_app()
