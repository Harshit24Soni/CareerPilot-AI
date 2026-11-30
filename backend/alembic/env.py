"""Alembic migration environment configured for sync psycopg3 and SQLAlchemy 2.0 metadata."""

from __future__ import annotations

import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

import app.core.settings_model  # noqa: F401
import app.modules.audit.models  # noqa: F401
import app.modules.candidate.models  # noqa: F401
import app.modules.notifications.models  # noqa: F401
import app.modules.resume.models  # noqa: F401
from alembic import context
from app.core.config import get_settings, normalize_postgres_url
from app.core.models_base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def resolve_database_url() -> str:
    """Resolve sync psycopg3 database URL from CLI `-x`, config, or environment."""
    x_args = context.get_x_argument(as_dictionary=True)
    x_db_url = x_args.get("db_url")
    if isinstance(x_db_url, str) and x_db_url.strip():
        return normalize_postgres_url(x_db_url)

    configured_url = config.get_main_option("sqlalchemy.url")
    if isinstance(configured_url, str) and configured_url.strip():
        return normalize_postgres_url(configured_url)

    env_alembic_url = os.environ.get("ALEMBIC_DATABASE_URL", "").strip()
    if env_alembic_url:
        return normalize_postgres_url(env_alembic_url)

    env_db_url = os.environ.get("DATABASE_URL", "").strip()
    if env_db_url:
        return normalize_postgres_url(env_db_url)

    settings = get_settings()
    return settings.alembic_database_url or settings.effective_database_url


def run_migrations_offline() -> None:
    """Run migrations in offline SQL generation mode."""
    url = resolve_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live PostgreSQL 18 connection using sync psycopg3."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = resolve_database_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": 5},
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
