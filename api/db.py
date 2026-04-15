"""Postgres connection pool and auto-migration for AD Check API."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import asyncpg

logger = logging.getLogger(__name__)

pool: asyncpg.Pool | None = None

_MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def _parse_database_url(url: str) -> dict:
    """Parse DATABASE_URL into asyncpg-compatible connection kwargs.

    Handles both standard TCP and Cloud SQL Unix socket formats:
    - TCP: postgresql://user:pass@host:port/dbname
    - Unix: postgresql://user:pass@/dbname?host=/cloudsql/project:region:instance
    """
    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    kwargs: dict = {
        "user": parsed.username or "postgres",
        "database": parsed.path.lstrip("/") or "postgres",
        "min_size": 2,
        "max_size": 10,
        "command_timeout": 30,
    }

    if parsed.password:
        kwargs["password"] = parsed.password

    # Cloud SQL Unix socket: host is in query params
    if "host" in params:
        socket_dir = params["host"][0]
        kwargs["host"] = socket_dir
        logger.info("Using Unix socket: %s", socket_dir)
    elif parsed.hostname:
        kwargs["host"] = parsed.hostname
        if parsed.port:
            kwargs["port"] = parsed.port
        logger.info("Using TCP: %s:%s", parsed.hostname, parsed.port or 5432)
    else:
        raise RuntimeError(f"Cannot parse DATABASE_URL: no host found")

    return kwargs


async def init_pool() -> asyncpg.Pool:
    """Create the asyncpg connection pool and run migrations if needed."""
    global pool

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL environment variable is required")

    conn_kwargs = _parse_database_url(database_url)
    logger.info("Connecting to Postgres (db=%s)...", conn_kwargs.get("database"))
    pool = await asyncpg.create_pool(**conn_kwargs)

    # Auto-migrate: apply 001_init.sql if tables don't exist
    async with pool.acquire() as conn:
        result = await conn.fetchval(
            "SELECT to_regclass('public.users')"
        )
        if result is None:
            logger.info("Tables not found, running initial migration...")
            sql = (_MIGRATIONS_DIR / "001_init.sql").read_text()
            await conn.execute(sql)
            logger.info("Migration 001_init.sql applied successfully")
        else:
            logger.info("Tables already exist, skipping migration")

    logger.info("Postgres pool ready (min=2, max=10)")
    return pool


async def close_pool() -> None:
    """Close the connection pool."""
    global pool
    if pool is not None:
        await pool.close()
        pool = None
        logger.info("Postgres pool closed")


def get_pool() -> asyncpg.Pool:
    """Get the active connection pool. Raises if not initialized."""
    if pool is None:
        raise RuntimeError("Database pool not initialized")
    return pool


async def check_db_health() -> bool:
    """Check if the database is reachable."""
    try:
        p = get_pool()
        async with p.acquire() as conn:
            await conn.fetchval("SELECT 1")
        return True
    except Exception:
        return False
