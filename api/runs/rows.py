# The first rows of a step's table in a run, as text, shaped like the preview of an input.
from typing import Any

import psycopg
from psycopg import sql

from api import db
from api.errors import AppError
from api.notes.schema import Check
from api.tables.schema import RowColumn, Rows

NOT_RUN = "This check has not run yet."
# Postgres type names as the builder reads them, the same words as the step tables use
TYPE_WORDS = {
    "int2": "integer",
    "int4": "integer",
    "int8": "integer",
    "numeric": "decimal",
    "float4": "decimal",
    "float8": "decimal",
    "varchar": "text",
    "bool": "boolean",
}


def read(conn: psycopg.Connection[Any], run_id: int, ran: dict[str, Any], limit: int) -> Rows:
    """`ran` is the state of one step of the run: its table, its row count and its columns."""
    relation = sql.Identifier(f"r_{run_id}", ran["table"])
    columns = ran["columns"]
    select = sql.SQL(", ").join(
        sql.SQL("{}::text").format(sql.Identifier(c["name"])) for c in columns
    )
    found = conn.execute(sql.SQL("select {} from {} limit {}").format(select, relation, limit))
    return Rows(
        total=ran["rows"],
        columns=[RowColumn(name=c["name"], type=c["type"]) for c in columns],
        rows=[list(r) for r in found.fetchall()],
    )


def of_check(run_id: int, ran: dict[str, Any] | None, check: Check, limit: int) -> Rows:
    """The rows that break a check: its own SELECT, read again as the runner, cut at `limit`."""
    if ran is None or ran["state"] in ("planned", "running"):
        raise AppError("not_found", NOT_RUN)
    if ran["state"] == "error":
        raise AppError("not_found", f"This check could not run: {ran['error']}")
    query = check.sql.strip().rstrip(";")
    with db.as_runner(f"r_{run_id}") as conn:
        wrapped = sql.SQL("select * from ({}) q limit {}").format(sql.SQL(query), limit)
        found = conn.execute(wrapped)
        names = conn.adapters.types
        columns = [
            RowColumn(name=c.name, type=_word(names.get(c.type_code), c.type_code))
            for c in found.description or []
        ]
        rows = [[None if v is None else _text(v) for v in r] for r in found.fetchall()]
    return Rows(total=ran["rows"], columns=columns, rows=rows)


def _word(info: Any, oid: int) -> str:
    name = info.name if info else str(oid)
    return TYPE_WORDS.get(name, name)


def _text(value: Any) -> str:
    return str(value).lower() if isinstance(value, bool) else str(value)
