# Two runs compared output by output, in the database: EXCEPT ALL both ways on the common columns.
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql

from api import db
from api.notes.schema import Note
from api.runs.runner import TYPE_NAMES
from api.tables.schema import RowColumn, Rows

Column = dict[str, str]
OWN_QUERY = "own_query"  # the table a builder's pasted query is read into, in the scratch schema


@dataclass
class Side:
    run_id: int
    note: Note
    run: dict[str, Any]  # as runs.store.states_of gives it


def columns(before: list[Column], after: list[Column]) -> tuple[list[str], list[str], list[str]]:
    """Common, added, removed. A column whose type changed is both removed and added. Pure."""
    was = {c["name"]: c["type"] for c in before}
    common = [c["name"] for c in after if was.get(c["name"]) == c["type"]]
    added = [c["name"] for c in after if c["name"] not in common]
    removed = [c["name"] for c in before if c["name"] not in common]
    return common, added, removed


def compare_runs(before: Side, after: Side, with_: str) -> dict[str, Any]:
    """Each output in both versions, compared as multisets of rows on their common columns."""
    outputs = {}
    for output in after.note.outputs:
        was = next((o for o in before.note.outputs if o.id == output.id), None)
        if was is None:
            continue
        b, a = before.run["steps"].get(was.step), after.run["steps"].get(output.step)
        if b and a and b.get("table") and a.get("table"):
            outputs[output.id] = _compare(before.run_id, b, after.run_id, a)
    return {"with": with_, "against": before.run_id, "outputs": outputs}


def rows_only_in(
    before: tuple[int, dict[str, Any]], after: tuple[int, dict[str, Any]], side: str, limit: int
) -> Rows:
    """The first rows only one side has: `side` is "before" or "after". Each is (run id, step)."""
    common, _, _ = columns(before[1]["columns"], after[1]["columns"])
    left, right = (before, after) if side == "before" else (after, before)
    shown = [c for c in left[1]["columns"] if c["name"] in common]
    with db.as_runner(f"r_{after[0]}") as conn:
        if not common:
            return Rows(total=0, columns=[], rows=[])
        only = _only(common, _table(*left), _table(*right))
        total = _count(conn, only)
        found = conn.execute(
            sql.SQL("select {} from ({}) q limit {}").format(_as_text(common), only, limit)
        ).fetchall()
    return Rows(
        total=total,
        columns=[RowColumn(name=c["name"], type=c["type"]) for c in shown],
        rows=[list(r) for r in found],
    )


def _compare(before_id: int, b: dict[str, Any], after_id: int, a: dict[str, Any]) -> dict[str, Any]:
    common, added, removed = columns(b["columns"] or [], a["columns"] or [])
    if common:
        with db.as_runner(f"r_{after_id}") as conn:
            left, right = _table(before_id, b), _table(after_id, a)
            only_before = _count(conn, _only(common, left, right))
            only_after = _count(conn, _only(common, right, left))
    else:  # nothing in common: every row is on one side only
        only_before, only_after = b["rows"], a["rows"]
    return {
        "rows_before": b["rows"],
        "rows_after": a["rows"],
        "only_before": only_before,
        "only_after": only_after,
        "columns_added": added,
        "columns_removed": removed,
        "same": only_before == 0 and only_after == 0 and not added and not removed,
    }


def against_query(schema: str, query: str, step: dict[str, Any]) -> dict[str, Any]:
    """A builder's own SELECT against a step's table, both read in one scratch schema: "before" is
    the query, "after" the note. The query runs as the runner, once, into a table dropped after."""
    mine = sql.Identifier(OWN_QUERY)
    with db.as_runner(schema) as conn:
        conn.execute(sql.SQL("drop table if exists {}").format(mine))
        conn.execute(sql.SQL("create table {} as ").format(mine) + sql.SQL(query))
        found = conn.execute(
            "select column_name, data_type from information_schema.columns "
            "where table_schema = %s and table_name = %s order by ordinal_position",
            (schema, OWN_QUERY),
        ).fetchall()
        theirs = [{"name": n, "type": TYPE_NAMES.get(t, t)} for n, t in found]
        rows = _count(conn, sql.SQL("select * from {}").format(mine))
        common, added, removed = columns(theirs, step["columns"])
        note = sql.Identifier(step["table"])
        only_before = _count(conn, _only(common, mine, note)) if common else rows
        only_after = _count(conn, _only(common, note, mine)) if common else step["rows"]
        conn.execute(sql.SQL("drop table {}").format(mine))
    return {
        "rows_before": rows,
        "rows_after": step["rows"],
        "only_before": only_before,
        "only_after": only_after,
        "columns_added": added,
        "columns_removed": removed,
        "same": only_before == 0 and only_after == 0 and not added and not removed,
    }


def _table(run_id: int, step: dict[str, Any]) -> sql.Identifier:
    return sql.Identifier(f"r_{run_id}", step["table"])


def _only(common: list[str], left: sql.Identifier, right: sql.Identifier) -> sql.Composed:
    names = sql.SQL(", ").join(sql.Identifier(c) for c in common)
    return sql.SQL("select {} from {} except all select {} from {}").format(
        names, left, names, right
    )


def _as_text(common: list[str]) -> sql.Composed:
    return sql.SQL(", ").join(sql.SQL("{}::text").format(sql.Identifier(c)) for c in common)


def _count(conn: psycopg.Connection[Any], query: sql.Composed) -> int:
    row = conn.execute(sql.SQL("select count(*) from ({}) q").format(query)).fetchone()
    assert row is not None
    return int(row[0])
