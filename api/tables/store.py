# Every SQL statement on app.tables, and the reads and drops of the raw.<table> tables.
from typing import Any

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from api import settings

TABLE_FIELDS = "id, name, label, file_name, sha256, rows, columns"


def list_tables(conn: psycopg.Connection[Any]) -> list[dict[str, Any]]:
    cursor = conn.execute(f"select {TABLE_FIELDS} from app.tables order by created_at, name")
    return _dicts(cursor)


def profiles(conn: psycopg.Connection[Any]) -> dict[str, list[dict[str, Any]]]:
    """The profile of each table's columns, by table name."""
    found = conn.execute("select name, profile from app.tables").fetchall()
    return {name: profile for name, profile in found}


def get(conn: psycopg.Connection[Any], table_id: str) -> dict[str, Any] | None:
    cursor = conn.execute(f"select {TABLE_FIELDS} from app.tables where id = %s", (table_id,))
    found = _dicts(cursor)
    return found[0] if found else None


def get_by_name(conn: psycopg.Connection[Any], name: str) -> dict[str, Any] | None:
    cursor = conn.execute(f"select {TABLE_FIELDS} from app.tables where name = %s", (name,))
    found = _dicts(cursor)
    return found[0] if found else None


def count(conn: psycopg.Connection[Any]) -> int:
    row = conn.execute("select count(*) from app.tables").fetchone()
    assert row is not None
    return int(row[0])


def database_fill(conn: psycopg.Connection[Any]) -> float:
    """How full the database is, from 0 to 1, against the size of the hosted plan."""
    row = conn.execute("select pg_database_size(current_database())").fetchone()
    assert row is not None
    return float(row[0]) / settings.DB_BYTES


def insert(conn: psycopg.Connection[Any], row: dict[str, Any], profile: list[Any]) -> None:
    conn.execute(
        "insert into app.tables (id, name, label, file_name, sha256, rows, columns, profile) "
        "values (%s, %s, %s, %s, %s, %s, %s, %s)",
        (
            row["id"],
            row["name"],
            row["label"],
            row["file_name"],
            row["sha256"],
            row["rows"],
            Jsonb(row["columns"]),
            Jsonb(profile),
        ),
    )


def delete(conn: psycopg.Connection[Any], table: dict[str, Any]) -> None:
    conn.execute("delete from app.tables where id = %s", (table["id"],))
    conn.execute(sql.SQL("drop table if exists {}").format(sql.Identifier("raw", table["name"])))


def views_onto(conn: psycopg.Connection[Any], name: str) -> list[tuple[str, str]]:
    """Every view onto raw.<name>, as (schema, view): the inputs of run and ask schemas."""
    found = conn.execute(
        "select distinct n.nspname, v.relname from pg_depend d "
        "join pg_rewrite w on w.oid = d.objid "
        "join pg_class v on v.oid = w.ev_class and v.relkind = 'v' "
        "join pg_namespace n on n.oid = v.relnamespace "
        "where d.refobjid = to_regclass(format('%%I.%%I', 'raw', %s::text)) "
        "and v.oid <> d.refobjid",
        (name,),
    ).fetchall()
    return [(schema, view) for schema, view in found]


def make_view(conn: psycopg.Connection[Any], schema: str, view: str, table: str) -> None:
    """A view onto raw.<table> that the runner may read: how a run or an ask sees an input."""
    made = sql.Identifier(schema, view)
    conn.execute(
        sql.SQL("create view {} as select * from {}").format(made, sql.Identifier("raw", table))
    )
    conn.execute(
        sql.SQL("grant select on {} to {}").format(made, sql.Identifier(settings.RUNNER_ROLE))
    )


def drop_view(conn: psycopg.Connection[Any], schema: str, view: str) -> None:
    conn.execute(sql.SQL("drop view {}").format(sql.Identifier(schema, view)))


def preview(
    conn: psycopg.Connection[Any], table: dict[str, Any], limit: int
) -> tuple[int, list[list[str | None]]]:
    """The row total and the first rows, every value as text."""
    relation = sql.Identifier("raw", table["name"])
    columns = sql.SQL(", ").join(
        sql.SQL("{}::text").format(sql.Identifier(c["name"])) for c in table["columns"]
    )
    rows = conn.execute(sql.SQL("select {} from {} limit {}").format(columns, relation, limit))
    return table["rows"], [list(r) for r in rows.fetchall()]


def _dicts(cursor: psycopg.Cursor[Any]) -> list[dict[str, Any]]:
    names = [d.name for d in cursor.description or []]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
