# The first rows of a step's table in a run, as text, shaped like the preview of an input.
from typing import Any

import psycopg
from psycopg import sql

from api.tables.schema import RowColumn, Rows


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
