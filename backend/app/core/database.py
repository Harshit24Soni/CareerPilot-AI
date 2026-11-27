"""SQLAlchemy 2.0 async engine, transactional session dependency, and health probe."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings, is_transaction_pooler_url


def build_connect_args(database_url: str) -> dict[str, Any]:
    """Build psycopg v3 connection arguments (including Supavisor :6543 compatibility)."""
    connect_args: dict[str, Any] = {"connect_timeout": 5}
    if is_transaction_pooler_url(database_url):
        # Supavisor transaction pooling (:6543) breaks named prepared statements.
        connect_args["prepare_threshold"] = None
    return connect_args


def create_engine_for_url(database_url: str, settings: Settings) -> AsyncEngine:
    """Create a configured SQLAlchemy 2.0 AsyncEngine."""
    is_pooler = is_transaction_pooler_url(database_url)
    pool_size = min(settings.db_pool_size, 3) if is_pooler else settings.db_pool_size
    max_overflow = min(settings.db_max_overflow, 2) if is_pooler else settings.db_max_overflow
    return create_async_engine(
        database_url,
        echo=False,
        pool_pre_ping=True,
        pool_size=pool_size,
        max_overflow=max_overflow,
        connect_args=build_connect_args(database_url),
    )


class DatabaseManager:
    """Manages lifecycle of the AsyncEngine and session factory."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.engine: AsyncEngine = create_engine_for_url(settings.effective_database_url, settings)
        self.session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

    async def dispose(self) -> None:
        await self.engine.dispose()

    async def check_health(
        self, timeout_seconds: float | None = None
    ) -> tuple[bool, float, str | None]:
        """Run a bounded `SELECT 1` probe and return `(ok, latency_ms, sanitized_error)`."""
        timeout = timeout_seconds or self.settings.db_health_timeout_seconds
        started = time.perf_counter()

        async def _probe() -> None:
            async with self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))

        try:
            await asyncio.wait_for(_probe(), timeout=timeout)
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return True, elapsed_ms, None
        except TimeoutError:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return False, elapsed_ms, "Database health check timed out."
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            # Never expose raw connection strings, credentials, or SQL details.
            return False, elapsed_ms, f"Database unavailable ({exc.__class__.__name__})."


_db_manager: DatabaseManager | None = None


def get_db_manager(settings: Settings | None = None) -> DatabaseManager:
    """Return or initialize the singleton DatabaseManager."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager(settings or get_settings())
    return _db_manager


def set_db_manager(manager: DatabaseManager | None) -> None:
    """Override or clear the singleton DatabaseManager (primarily for tests/lifespan)."""
    global _db_manager
    _db_manager = manager


async def get_db() -> AsyncIterator[AsyncSession]:
    """Provide a transactional SQLAlchemy AsyncSession per request."""
    manager = get_db_manager()
    async with manager.session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_db_health(timeout_seconds: float | None = None) -> tuple[bool, float, str | None]:
    """Execute readiness probe on the configured DatabaseManager."""
    return await get_db_manager().check_health(timeout_seconds=timeout_seconds)
