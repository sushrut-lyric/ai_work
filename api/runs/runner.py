# The run rule: a table for each step in a schema for each run, copied when the hash is unchanged.
import hashlib
import time
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql

from api import db, settings
from api.notes.schema import Note, Step, step_sql
from api.runs import schemas, store
from api.runs.validate import reads_of
from api.tables.schema import Table

TYPE_NAMES = {
    "bigint": "integer",
    "integer": "integer",
    "numeric": "decimal",
    "double precision": "decimal",
    "date": "date",
    "text": "text",
    "boolean": "boolean",
}


@dataclass
class RunResult:
    run_id: int
    ok: bool  # every step ran or was copied. A failed check does not make this false
    error: str | None


class StepFailed(Exception):
    """A step the database refused, or that made too many rows. The words are the database's."""


def digest(query: str, read_hashes: list[str]) -> str:
    text = " ".join(query.split()) + "|" + "|".join(read_hashes)
    return hashlib.sha256(text.encode()).hexdigest()[: settings.HASH_CHARS]


def run_version(
    note_id: str, version_n: int, note: Note, tables: list[Table], previous_run: int | None
) -> RunResult:
    """Runs every step, then every check. Progress is written to the database as it goes."""
    hashes = {t.table: t.hash for t in tables}
    known = set(hashes) | {s.table for s in note.steps}
    plan = [(s, reads_of(step_sql(s), known - {s.table})) for s in note.steps]
    checks = [(c, reads_of(c.sql.strip().rstrip(";"), known)) for c in note.checks]
    with db.connection() as conn:
        run_id = store.create_run(
            conn,
            note_id,
            version_n,
            dict(hashes),
            [(s.id, s.table, reads) for s, reads in plan],
            [(c.id, reads) for c, reads in checks],
        )
        schema = f"r_{run_id}"
        # Only what the note reads: a view holds its table, and an unread table can be deleted
        read = {t for _, reads in plan + checks for t in reads}
        schemas.make(conn, schema, [t for t in tables if t.table in read])
        copies = schemas.copyable(conn, previous_run)
    error = _run_steps(run_id, schema, plan, hashes, copies)
    if error is None:
        _run_checks(run_id, schema, checks, hashes)
    with db.connection() as conn:
        store.finish(conn, run_id, "failed" if error else "ok", error)
    if error:
        schemas.drop([schema])
    return RunResult(run_id, error is None, error)


def _run_steps(
    run_id: int,
    schema: str,
    plan: list[tuple[Step, list[str]]],
    hashes: dict[str, str],
    copies: dict[str, str],
) -> str | None:
    for step, reads in plan:
        query = step_sql(step)
        hashes[step.table] = h = digest(query, [hashes[r] for r in reads])
        with db.connection() as conn:
            store.mark_step(conn, run_id, step.id, "running", h)
        started = time.monotonic()
        try:
            result = _make_table(schema, step.table, query, copies.get(h))
        except (StepFailed, psycopg.Error) as failure:
            message = _words(failure)
            with db.connection() as conn:
                store.mark_step(conn, run_id, step.id, "failed", error=message)
            return f"{step.id}: {message}"
        result["ms"] = int((time.monotonic() - started) * 1000)
        with db.connection() as conn:
            store.mark_step(
                conn, run_id, step.id, "reused" if h in copies else "ran", result=result
            )
    return None


def _make_table(schema: str, table: str, query: str, copy_of: str | None) -> dict[str, Any]:
    name = sql.Identifier(table)
    with db.as_runner(schema) as conn:
        if copy_of:
            source = sql.Identifier(*copy_of.split("."))
            conn.execute(sql.SQL("create table {} as table {}").format(name, source))
        else:
            conn.execute(sql.SQL("create table {} as ").format(name) + sql.SQL(query))
        row = conn.execute(sql.SQL("select count(*) from {}").format(name)).fetchone()
        assert row is not None
        if row[0] > settings.MAX_STEP_ROWS:
            raise StepFailed(
                f"The step made {row[0]:,} rows. A step may make at most "
                f"{settings.MAX_STEP_ROWS:,}."
            )
        found = conn.execute(
            "select column_name, data_type from information_schema.columns "
            "where table_schema = %s and table_name = %s order by ordinal_position",
            (schema, table),
        ).fetchall()
    return {
        "rows": row[0],
        "columns": [{"name": n, "type": TYPE_NAMES.get(t, t)} for n, t in found],
    }


def _run_checks(run_id: int, schema: str, checks: list[Any], hashes: dict[str, str]) -> None:
    for check, reads in checks:
        query = check.sql.strip().rstrip(";")
        h = digest(query, [hashes[r] for r in reads])
        with db.connection() as conn:
            store.mark_check(conn, run_id, check.id, "running", h)
        started = time.monotonic()
        try:
            with db.as_runner(schema) as conn:
                row = conn.execute(
                    sql.SQL("select count(*) from (") + sql.SQL(query) + sql.SQL(") q")
                ).fetchone()
        except psycopg.Error as failure:
            with db.connection() as conn:
                store.mark_check(conn, run_id, check.id, "error", error=_words(failure))
            continue
        assert row is not None
        ms = int((time.monotonic() - started) * 1000)
        with db.connection() as conn:
            state = "passed" if row[0] == 0 else "failed"
            store.mark_check(conn, run_id, check.id, state, rows=row[0], ms=ms)


def _words(failure: Exception) -> str:
    if isinstance(failure, psycopg.Error) and failure.diag.message_primary:
        return failure.diag.message_primary
    return str(failure)
