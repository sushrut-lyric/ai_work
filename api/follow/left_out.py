# Left out: per table a step reads, its rows with no row in the step, compared on what it carries.
from typing import Any

import psycopg
from psycopg import sql

from api import db, settings
from api.follow import store
from api.follow.steps import Step, Walk


def left_out(conn: psycopg.Connection[Any], walk: Walk, step_id: str) -> list[dict[str, Any]]:
    """Worked out on the first open of the tab and kept with the run step (FR-408)."""
    step = walk.step(step_id)
    kept = store.left_out_of(conn, walk.run_id, step.id)
    if kept is not None:
        return kept
    with db.as_runner(walk.schema) as runner:
        found = [_of(runner, walk, step, table) for table in step.reads]
    store.set_left_out(conn, walk.run_id, step.id, found)
    return found


def pairs(step: Step, table: str) -> list[tuple[str, str]]:
    """(its name in the step, its name in the table) for each column the step carries from it."""
    return [(out, src) for out, (t, src) in step.carries.items() if t == table]


def _of(conn: psycopg.Connection[Any], walk: Walk, step: Step, table: str) -> dict[str, Any]:
    on = pairs(step, table)
    entry: dict[str, Any] = {"from": walk.ids.get(table, table), "on": [src for _, src in on]}
    if not on:  # read inside a condition, or every column taken from it is computed
        return entry | {"total": None, "columns": [], "rows": []}
    names = [src for _, src in on]
    query = sql.SQL("select {} from {} except select {} from {}").format(
        sql.SQL(", ").join(sql.Identifier(n) for n in names),
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(out) for out, _ in on),
        sql.Identifier(step.table),
    )
    total = conn.execute(sql.SQL("select count(*) from ({}) q").format(query)).fetchone()
    shown = sql.SQL(", ").join(sql.SQL("{}::text").format(sql.Identifier(n)) for n in names)
    rows = conn.execute(
        sql.SQL("select {} from ({}) q limit {}").format(shown, query, settings.FOLLOW_ROWS)
    ).fetchall()
    return entry | {
        "total": total[0] if total else 0,
        "columns": names,
        "rows": [list(r) for r in rows],
    }
