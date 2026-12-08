# Follow a row, or the rows a filter keeps, back: for every table upstream, the rows they came from.
# The start is a step, or from phase 5 a check, whose own SELECT is read as the start's rows.
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql

from api import db, settings
from api.errors import AppError
from api.follow.carries import Keys, check_keys
from api.follow.steps import Step, Walk
from api.runs import rows as run_rows
from api.tables import lens as lenses

NOT_UPSTREAM = "That table is not upstream of what you follow."
# Keys: {a table upstream: {its column: the column of the start it matches}}


@dataclass
class Start:
    table: str  # the step's table, or the check's id: never a table upstream
    relation: sql.Composable  # what `s` is in the SQL: a table of the run, or the check's SELECT
    columns: list[dict[str, Any]]
    keys: Keys  # the tables it reads, keyed to its columns
    stop: dict[str, str]  # a table it reads with no key, and who stops it


def own_keys(table: str, columns: list[str]) -> Keys:
    """A step starts from its own table, every column matching itself."""
    return {table: {c: c for c in columns}}


def walk_back(steps: list[Step], start: Keys) -> tuple[Keys, dict[str, str]]:
    """From the last step to the first, each table a step reads is handed the columns it carries
    from it, renamed back. Pure. And the step that stops a table nothing is carried into."""
    keys: Keys = {t: dict(on) for t, on in start.items()}
    stop: dict[str, str] = {}
    for s in reversed(steps):
        have = keys.get(s.table)
        if have is None:
            continue  # not upstream of the start
        for table in s.reads:
            found = {
                src: have[out] for out, (t, src) in s.carries.items() if t == table and out in have
            }
            keys.setdefault(table, {}).update(found)
            if not found:
                stop.setdefault(table, s.id)
    return keys, stop


def row_filter(row: dict[str, str | None]) -> lenses.Filter:
    """One row is the filter that keeps it: each value as it is, or empty."""
    rules = [
        lenses.Rule(column=c, op="blank") if v is None else lenses.Rule(column=c, op="is", value=v)
        for c, v in row.items()
    ]
    return lenses.Filter(any=False, rules=rules)


def follow(
    walk: Walk,
    start: str,
    f: lenses.Filter,
    only: str | None = None,
    extra: lenses.Lens | None = None,
) -> dict[str, Any]:
    """`start` is a step, an output or a check. Every table upstream, by card id, or only one of
    them with the builder's own lens on top. Values reach the database as parameters."""
    with db.as_runner(walk.schema) as conn:
        begin = (
            _check_start(conn, walk, start) if start in walk.checks else _step_start(walk, start)
        )
        keys, stop = walk_back(walk.steps, begin.keys)
        stop = begin.stop | stop
        tables = {walk.ids.get(t, t): t for t in keys if t != begin.table}
        tables |= {walk.ids.get(t, t): t for t in begin.stop}
        if only is not None and only not in tables:
            raise AppError("not_found", NOT_UPSTREAM)
        picked = [only] if only else list(tables)
        at = {
            card: _at(conn, walk, begin, f, tables[card], keys.get(tables[card], {}), stop, extra)
            for card in picked
        }
    return at[only] if only else {"at": at}


def _step_start(walk: Walk, start: str) -> Start:
    step = walk.step(start)
    cols = walk.columns[step.table]
    keys = own_keys(step.table, walk.names(step.table))
    return Start(step.table, sql.Identifier(step.table), cols, keys, {})


def _check_start(conn: psycopg.Connection[Any], walk: Walk, check_id: str) -> Start:
    """The check's SELECT, as validated when the note was saved, read in the runner like its rows.
    A table it reads that its rows cannot be tied to is stopped at the check."""
    query, reads = walk.checks[check_id]
    relation = sql.SQL("({})").format(sql.SQL(query))
    found = conn.execute(sql.SQL("select * from {} s limit 0").format(relation))
    types = conn.adapters.types
    cols = [
        {"name": c.name, "type": run_rows.type_word(types.get(c.type_code), c.type_code)}
        for c in found.description or []
    ]
    names = {t: walk.names(t) for t in walk.columns}
    keys = check_keys(query, [c["name"] for c in cols], names)
    stop = {t: check_id for t in reads if t not in keys}
    return Start(check_id, relation, cols, keys, stop)


def _at(
    conn: psycopg.Connection[Any],
    walk: Walk,
    start: Start,
    f: lenses.Filter,
    table: str,
    on: dict[str, str],
    stop: dict[str, str],
    extra: lenses.Lens | None,
) -> dict[str, Any]:
    if not on:
        return {"matched": [], "rules": [], "stop": stop.get(table)}
    where, params = lenses.where_of(f, start.columns, alias="s")
    match = sql.SQL(" and ").join(
        sql.SQL("{} is not distinct from {}").format(
            sql.Identifier("t", mine), sql.Identifier("s", theirs)
        )
        for mine, theirs in on.items()
    )
    own = extra or lenses.Lens()
    more, more_params = lenses.where_of(own.filter, walk.columns[table], alias="t")
    body = sql.SQL("from {} t where exists (select 1 from {} s where {} and {}) and {}").format(
        sql.Identifier(table), start.relation, where, match, more
    )
    args = params + more_params
    names = walk.names(table)
    shown = sql.SQL(", ").join(sql.SQL("{}::text").format(sql.Identifier("t", n)) for n in names)
    total = conn.execute(sql.SQL("select count(*) {}").format(body), args).fetchone()
    order = lenses.order_of(own.sort, walk.columns[table])
    rows = conn.execute(
        sql.SQL("select {} {}{} limit {}").format(shown, body, order, settings.FOLLOW_ROWS), args
    ).fetchall()
    return {
        "matched": list(on),
        "rules": _rules(f, on),
        "total": total[0] if total else 0,
        "columns": [{"name": c["name"], "type": c["type"]} for c in walk.columns[table]],
        "rows": [list(r) for r in rows],
    }


def _rules(f: lenses.Filter, on: dict[str, str]) -> list[dict[str, str]]:
    """What the Filter panel shows locked on this table: the rules on columns carried here, under
    its own names. A filter of "any" has no rule that holds on its own, so it shows none."""
    if f.any:
        return []
    back = {theirs: mine for mine, theirs in on.items()}
    return [
        r.model_copy(update={"column": back[r.column]}).model_dump()
        for r in f.rules
        if r.column in back
    ]
