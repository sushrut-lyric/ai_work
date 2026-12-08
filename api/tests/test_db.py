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


def test_migration_010_gives_the_tables_already_there_to_n1_and_moves_their_rows() -> None:
    """What the shared database had before M18: tables of no note, rows in raw. Rolled back."""
    migration = (db.MIGRATIONS / "010_note_tables.sql").read_text().encode()
    with db.connection() as conn, conn.transaction(force_rollback=True):
        conn.execute("alter table app.tables drop constraint tables_note_key")
        conn.execute("alter table app.tables drop constraint tables_note_name_key")
        conn.execute("alter table app.tables alter column note_id drop not null")
        conn.execute("create table raw.zz_old (a int)")
        conn.execute("insert into raw.zz_old values (1), (2)")
        conn.execute(
            "insert into app.tables (id, name, label, file_name, sha256, rows, columns, profile) "
            "values ('t_zz_old', 'zz_old', 'zz old', 'zz old.csv', 'x', 2, '[]', '[]')"
        )
        conn.execute(migration)
        conn.execute(migration)  # safe to run again, as every start does
        owner = conn.execute("select note_id from app.tables where id = 't_zz_old'").fetchone()
        moved = conn.execute("select count(*) from raw_n1.zz_old").fetchone()
        assert owner == ("n1",) and moved == (2,)
        assert conn.execute("select to_regclass('raw.zz_old')").fetchone() == (None,)
