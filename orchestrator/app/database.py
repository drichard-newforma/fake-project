"""Async Postgres connection pool via asyncpg."""

import asyncio
import logging
from typing import Optional

import asyncpg

from .config import settings

logger = logging.getLogger(__name__)

_pool: Optional[asyncpg.Pool] = None


async def get_pool() -> asyncpg.Pool:
    """Return the shared connection pool, creating it on first call."""
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            dsn=settings.database_url,
            min_size=2,
            max_size=10,
        )
    return _pool


async def close_pool() -> None:
    """Close the connection pool gracefully."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def execute_with_retry(
    query: str,
    *args,
    attempts: int = None,
    delay: float = None,
) -> None:
    """Execute a write query with retry on transient errors."""
    attempts = attempts or settings.db_retry_attempts
    delay = delay or settings.db_retry_delay_seconds
    pool = await get_pool()
    last_exc: Optional[Exception] = None
    for attempt in range(1, attempts + 1):
        try:
            await pool.execute(query, *args)
            return
        except (asyncpg.PostgresConnectionError, OSError) as exc:
            last_exc = exc
            logger.warning(
                "DB write attempt %d/%d failed: %s", attempt, attempts, exc
            )
            if attempt < attempts:
                await asyncio.sleep(delay)
    raise RuntimeError(
        f"DB write failed after {attempts} attempts"
    ) from last_exc


async def fetchrow_with_retry(
    query: str,
    *args,
    attempts: int = None,
    delay: float = None,
) -> Optional[asyncpg.Record]:
    attempts = attempts or settings.db_retry_attempts
    delay = delay or settings.db_retry_delay_seconds
    pool = await get_pool()
    last_exc: Optional[Exception] = None
    for attempt in range(1, attempts + 1):
        try:
            return await pool.fetchrow(query, *args)
        except (asyncpg.PostgresConnectionError, OSError) as exc:
            last_exc = exc
            logger.warning(
                "DB read attempt %d/%d failed: %s", attempt, attempts, exc
            )
            if attempt < attempts:
                await asyncio.sleep(delay)
    raise RuntimeError(
        f"DB read failed after {attempts} attempts"
    ) from last_exc


async def fetch_with_retry(
    query: str,
    *args,
    attempts: int = None,
    delay: float = None,
) -> list[asyncpg.Record]:
    attempts = attempts or settings.db_retry_attempts
    delay = delay or settings.db_retry_delay_seconds
    pool = await get_pool()
    last_exc: Optional[Exception] = None
    for attempt in range(1, attempts + 1):
        try:
            return await pool.fetch(query, *args)
        except (asyncpg.PostgresConnectionError, OSError) as exc:
            last_exc = exc
            logger.warning(
                "DB read attempt %d/%d failed: %s", attempt, attempts, exc
            )
            if attempt < attempts:
                await asyncio.sleep(delay)
    raise RuntimeError(
        f"DB read failed after {attempts} attempts"
    ) from last_exc
