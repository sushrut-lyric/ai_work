# Tests for db.py against Postgres: the migration, and what sql_runner can and cannot do.
import uuid
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import sql

from api import db

pytestmark = pytest.mark.usefixtures("database")


@pytest.fixture
def scratch_schema() -> Iterator[str]:
    name = f"test_{uuid.uuid4().hex[:12]}"
    with db.connection() as conn:
        conn.execute(sql.SQL("create schema {}").format(sql.Identifier(name)))
        conn.execute(
            sql.SQL("grant usage, create on schema {} to sql_runner").format(sql.Identifier(name))
        )
    yield name
    with db.connection() as conn:
        conn.execute(sql.SQL("drop schema {} cascade").format(sql.Identifier(name)))


def test_migrate_can_run_twice() -> None:
    db.migrate()
    db.migrate()
    with db.connection() as conn:
        roles = conn.execute("select count(*) from pg_roles where rolname = 'sql_runner'")
        assert roles.fetchone() == (1,)


def test_the_runner_creates_and_reads_inside_its_schema(scratch_schema: str) -> None:
    with db.as_runner(scratch_schema) as conn:
        conn.execute("create table t as select 1 as n")
        assert conn.execute("select n from t").fetchone() == (1,)
        assert conn.execute("select current_user").fetchone() == ("sql_runner",)


def test_the_runner_cannot_read_app_or_raw(scratch_schema: str) -> None:
    for schema in ("app", "raw"):
        with (
            pytest.raises(psycopg.errors.InsufficientPrivilege),
            db.as_runner(scratch_schema) as conn,
        ):
            conn.execute(sql.SQL("select 1 from {}.anything").format(sql.Identifier(schema)))


def test_the_runner_cannot_create_in_app(scratch_schema: str) -> None:
    with pytest.raises(psycopg.errors.InsufficientPrivilege), db.as_runner(scratch_schema) as conn:
        conn.execute("create table app.stolen as select 1 as n")


def test_the_runner_role_does_not_outlast_the_block(scratch_schema: str) -> None:
    with db.as_runner(scratch_schema):
        pass
    with db.connection() as conn:
        assert conn.execute("select current_user").fetchone() != ("sql_runner",)
