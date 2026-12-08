# The three tools that only read: list_tables, describe_table and run_query.
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import psycopg
from psycopg import sql

from api import db, settings
from api.agent.tools.context import Context
from api.runs.validate import sql_problem
from api.tables import store

Reply = dict[str, Any]


def list_tables(ctx: Context, _args: Reply) -> Reply:
    return {
        "tables": [
            {
                "table": t.table,
                "name": t.name,
                "rows": t.rows,
                "columns": [{"name": c.name, "type": c.type} for c in t.columns],
            }
            for t in ctx.tables
        ]
    }


def describe_table(ctx: Context, args: Reply) -> Reply:
    name = str(args.get("table", ""))
    table = next((t for t in ctx.tables if t.table == name), None)
    if table is None:
        return {"error": f"There is no table {name}. Call list_tables for the names."}
    profile = ctx.profiles.get(name, [])[: settings.PROFILE_COLUMNS]
    reply: Reply = {"table": name, "rows": table.rows, "columns": profile}
    if settings.SAMPLE_ROWS:
        with db.connection() as conn:
            row = store.get_by_name(conn, ctx.note_id, name)
            assert row is not None
            _, sample = store.preview(conn, row, settings.SAMPLE_ROWS)
        reply["sample_rows"] = sample
    return reply


def run_query(ctx: Context, args: Reply) -> Reply:
    query = str(args.get("sql", "")).strip().rstrip(";").strip()
    problem = sql_problem(query, set(ctx.visible))
    if problem:
        return {"error": problem}
    wrapped = sql.SQL("select * from ({}) q").format(sql.SQL(query))
    try:
        with db.as_runner(ctx.schema) as conn:
            total = conn.execute(sql.SQL("select count(*) from ({}) q").format(sql.SQL(query)))
            count = total.fetchone()
            cursor = conn.execute(
                wrapped + sql.SQL(" limit {}").format(sql.Literal(settings.QUERY_ROWS))
            )
            columns = [d.name for d in cursor.description or []]
            rows = [[_cell(v) for v in row] for row in cursor.fetchall()]
    except psycopg.Error as failure:
        return {"error": failure.diag.message_primary or str(failure)}
    assert count is not None
    return {"columns": columns, "rows": rows, "row_count": count[0]}


def _cell(value: Any) -> Any:
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, Decimal | float):
        return float(value)
    if isinstance(value, date | datetime):
        return value.isoformat()
    return str(value)
