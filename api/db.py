# The only door to Postgres: a pool, the startup migrations, and as_runner for generated SQL.
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql
from psycopg_pool import ConnectionPool, PoolTimeout

from api import settings

MIGRATIONS = Path(__file__).parent / "migrations"

_pool: ConnectionPool[Any] | None = None


def open_pool() -> None:
    global _pool
    if not settings.DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set")
    _pool = ConnectionPool(
        settings.DATABASE_URL,
        min_size=settings.POOL_MIN_SIZE,
        max_size=settings.POOL_MAX_SIZE,
        timeout=settings.POOL_TIMEOUT_S,
        check=ConnectionPool.check_connection,
        open=False,
    )
    _pool.open(wait=False)


def is_open() -> bool:
    return _pool is not None and not _pool.closed


def close_pool() -> None:
    if _pool is not None:
        _pool.close()


def _borrow(pool: ConnectionPool[Any]) -> psycopg.Connection[Any]:
    # The free database sleeps. A failed connect is tried once more before it is an error.
    conn: psycopg.Connection[Any]
    try:
        conn = pool.getconn()
    except (PoolTimeout, psycopg.OperationalError):
        conn = pool.getconn()
    return conn


@contextmanager
def connection() -> Iterator[psycopg.Connection[Any]]:
    """A connection that commits when the block ends and rolls back when it raises."""
    if _pool is None:
        raise RuntimeError("The database pool is not open")
    conn = _borrow(_pool)
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        _pool.putconn(conn)


def migrate() -> None:
    """Applies every file in migrations/, in name order. Each file is safe to run again."""
    with connection() as conn:
        for path in sorted(MIGRATIONS.glob("*.sql")):
            conn.execute(path.read_text().encode())


@contextmanager
def as_runner(schema: str) -> Iterator[psycopg.Connection[Any]]:
    """The only place SQL that came from the model runs.

    One transaction, as the role sql_runner, which sees one schema and has a timeout.
    SET LOCAL puts all three back when the transaction ends.
    """
    with connection() as conn, conn.transaction():
        conn.execute(sql.SQL("set local role {}").format(sql.Identifier(settings.RUNNER_ROLE)))
        conn.execute(sql.SQL("set local search_path = {}").format(sql.Identifier(schema)))
        conn.execute(
            sql.SQL("set local statement_timeout = {}").format(
                sql.Literal(settings.STATEMENT_TIMEOUT_MS)
            )
        )
        yield conn
