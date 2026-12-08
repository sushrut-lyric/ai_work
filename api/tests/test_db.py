# Tests for db.py against Postgres: the migration, and what sql_runner can and cannot do.
import uuid
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import sql
from psycopg.types.json import Jsonb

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


def test_migration_011_gives_a_table_to_the_notes_that_read_it() -> None:
    """After 010 on the deployed database, n1 had never been built but owned every table, and
    n2 read them all. A table moves to the one note that reads it, and is copied to a second."""
    migration = (db.MIGRATIONS / "011_tables_to_readers.sql").read_text().encode()
    columns = "(note_id, id, name, label, file_name, sha256, rows, columns, profile)"
    with db.connection() as conn, conn.transaction(force_rollback=True):
        for n in ("zz_a", "zz_b", "zz_c"):
            conn.execute("insert into app.notes (id) values (%s)", (n,))
        conn.execute("create schema raw_zz_a")
        for name in ("zz_one", "zz_two"):
            conn.execute(sql.SQL("create table raw_zz_a.{} (a int)").format(sql.Identifier(name)))
            conn.execute(
                sql.SQL("insert into raw_zz_a.{} values (1), (2)").format(sql.Identifier(name))
            )
            conn.execute(
                f"insert into app.tables {columns} values "
                "('zz_a', %s, %s, 'zz', 'zz.csv', 'x', 2, '[]', '[]')",
                (f"t_{name}", name),
            )
        for n, reads in (("zz_b", {"zz_one": "h", "zz_two": "h"}), ("zz_c", {"zz_two": "h"})):
            conn.execute(
                "insert into app.versions (note_id, n, doc, status)"
                " values (%s, 1, '{}', 'current')",
                (n,),
            )
            conn.execute(
                "insert into app.runs (note_id, version_n, status, inputs)"
                " values (%s, 1, 'ok', %s)",
                (n, Jsonb(reads)),
            )
        conn.execute(migration)
        conn.execute(migration)  # safe to run again, as every start does
        owners = conn.execute(
            "select name, array_agg(note_id order by note_id) from app.tables "
            "where name like 'zz\\_%' group by name order by name"
        ).fetchall()
        assert owners == [("zz_one", ["zz_b"]), ("zz_two", ["zz_b", "zz_c"])]
        for home in ("raw_zz_b.zz_one", "raw_zz_b.zz_two", "raw_zz_c.zz_two"):
            assert conn.execute(f"select count(*) from {home}").fetchone() == (2,)
        assert conn.execute("select to_regclass('raw_zz_a.zz_one')").fetchone() == (None,)
