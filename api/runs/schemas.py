# Run schemas: making one, copying from the previous run, dropping the ones no longer kept.
from typing import Any

import psycopg
from psycopg import sql

from api import db, settings
from api.notes import store as notes
from api.runs import store
from api.tables.schema import Table


def make(conn: psycopg.Connection[Any], schema: str, tables: list[Table]) -> None:
    """A run schema: the runner may create in it, and each input is a view onto its raw table."""
    name, runner = sql.Identifier(schema), sql.Identifier(settings.RUNNER_ROLE)
    conn.execute(sql.SQL("create schema {}").format(name))
    conn.execute(sql.SQL("grant usage, create on schema {} to {}").format(name, runner))
    for table in tables:
        make_view(conn, schema, table.table)


def make_view(conn: psycopg.Connection[Any], schema: str, table: str) -> None:
    """One input in a run schema: a view onto its raw table that the runner may read."""
    view = sql.Identifier(schema, table)
    conn.execute(
        sql.SQL("create view {} as select * from {}").format(view, sql.Identifier("raw", table))
    )
    conn.execute(
        sql.SQL("grant select on {} to {}").format(view, sql.Identifier(settings.RUNNER_ROLE))
    )


def copyable(conn: psycopg.Connection[Any], previous_run: int | None) -> dict[str, str]:
    """Hash to schema.table for the steps of the previous run, if its schema is still there."""
    if previous_run is None:
        return {}
    schema = f"r_{previous_run}"
    if not conn.execute("select 1 from pg_namespace where nspname = %s", (schema,)).fetchone():
        return {}
    return {h: f"{schema}.{t}" for h, t in store.tables_by_hash(conn, previous_run).items()}


def make_scratch(schema: str, tables: list[Table], current_run: int | None) -> list[str]:
    """A schema for one ask's questions: views onto the inputs and the steps of the current run."""
    with db.connection() as conn:
        make(conn, schema, tables)
        steps = []
        if current_run is not None:
            found = conn.execute(
                "select table_name from app.run_steps where run_id = %s", (current_run,)
            ).fetchall()
            steps = [r[0] for r in found]
    if current_run is not None:
        expose(schema, current_run, steps)
    return steps


def expose(schema: str, run_id: int, step_tables: list[str]) -> None:
    """Views in a scratch schema onto the step tables of one run, so a query can read them."""
    with db.as_runner(schema) as conn:
        for table in step_tables:
            # Dropped first: a draft may rename or drop a column, which "create or replace" refuses.
            conn.execute(sql.SQL("drop view if exists {}").format(sql.Identifier(table)))
            conn.execute(
                sql.SQL("create view {} as select * from {}").format(
                    sql.Identifier(table), sql.Identifier(f"r_{run_id}", table)
                )
            )


def drop(schemas: list[str]) -> None:
    with db.connection() as conn:
        for schema in schemas:
            conn.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(schema)))


def prune(note_id: str) -> None:
    """Drops the schemas of runs that are no longer the last good ones."""
    with db.connection() as conn:
        ids = store.stale_run_ids(conn, note_id)
    drop([f"r_{i}" for i in ids])


def drop_unread_inputs() -> None:
    """Frees the tables old runs viewed without reading, so a table no step reads can be deleted."""
    with db.connection() as conn:
        for schema, view in store.unread_input_views(conn):
            conn.execute(sql.SQL("drop view {}").format(sql.Identifier(schema, view)))


def recover() -> None:
    """Running runs are interrupted and building versions fail. Their schemas and ask schemas go."""
    with db.connection() as conn:
        ids = store.interrupt_running(conn)
        notes.fail_building(conn)
        scratch = conn.execute(
            "select nspname from pg_namespace where nspname like 'ask\\_%'"
        ).fetchall()
    drop([f"r_{i}" for i in ids] + [r[0] for r in scratch])
