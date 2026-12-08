# Every SQL statement on app.tables, and the reads and drops of the uploaded tables. Each note keeps
# its tables in a schema of its own, raw_<note>, so two notes can each have a table of one name.
from typing import Any

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from api import settings

TABLE_FIELDS = "note_id, id, name, label, file_name, sha256, rows, columns"


def home_of(note_id: str) -> str:
    """The schema that holds a note's uploaded tables."""
    return f"raw_{note_id}"


def relation(table: dict[str, Any]) -> sql.Identifier:
    return sql.Identifier(home_of(table["note_id"]), table["name"])


def list_tables(conn: psycopg.Connection[Any], note_id: str) -> list[dict[str, Any]]:
    """A note's tables, not the ones deleted and waiting for Undo."""
    cursor = conn.execute(
        f"select {TABLE_FIELDS} from app.tables where note_id = %s and not gone "
        "order by created_at, name",
        (note_id,),
    )
    return _dicts(cursor)


def profiles(conn: psycopg.Connection[Any], note_id: str) -> dict[str, list[dict[str, Any]]]:
    """The profile of each of a note's tables' columns, by table name."""
    found = conn.execute(
        "select name, profile from app.tables where note_id = %s and not gone", (note_id,)
    ).fetchall()
    return {name: profile for name, profile in found}


def get(
    conn: psycopg.Connection[Any], note_id: str, table_id: str, gone: bool = False
) -> dict[str, Any] | None:
    cursor = conn.execute(
        f"select {TABLE_FIELDS} from app.tables where note_id = %s and id = %s and gone = %s",
        (note_id, table_id, gone),
    )
    found = _dicts(cursor)
    return found[0] if found else None


def get_by_name(conn: psycopg.Connection[Any], note_id: str, name: str) -> dict[str, Any] | None:
    cursor = conn.execute(
        f"select {TABLE_FIELDS} from app.tables where note_id = %s and name = %s and not gone",
        (note_id, name),
    )
    found = _dicts(cursor)
    return found[0] if found else None


def count(conn: psycopg.Connection[Any], note_id: str) -> int:
    row = conn.execute(
        "select count(*) from app.tables where note_id = %s and not gone", (note_id,)
    ).fetchone()
    assert row is not None
    return int(row[0])


def set_gone(conn: psycopg.Connection[Any], table: dict[str, Any], gone: bool) -> None:
    """A deleted table is hidden first, so Undo can bring it back. `purge` drops it."""
    conn.execute(
        "update app.tables set gone = %s where note_id = %s and id = %s",
        (gone, table["note_id"], table["id"]),
    )


def purge(conn: psycopg.Connection[Any], note_id: str | None = None) -> None:
    """Drops the tables deleted before: of one note, or of every note at startup."""
    cursor = conn.execute(
        f"select {TABLE_FIELDS} from app.tables where gone and (%s::text is null or note_id = %s)",
        (note_id, note_id),
    )
    for table in _dicts(cursor):
        delete(conn, table)


def drop_note(conn: psycopg.Connection[Any], note_id: str) -> None:
    """Every table of a note, rows and all."""
    conn.execute("delete from app.tables where note_id = %s", (note_id,))
    conn.execute(
        sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(home_of(note_id)))
    )


def database_fill(conn: psycopg.Connection[Any]) -> float:
    """How full the database is, from 0 to 1, against the size of the hosted plan."""
    row = conn.execute("select pg_database_size(current_database())").fetchone()
    assert row is not None
    return float(row[0]) / settings.DB_BYTES


def insert(conn: psycopg.Connection[Any], row: dict[str, Any], profile: list[Any]) -> None:
    conn.execute(
        "insert into app.tables "
        "(note_id, id, name, label, file_name, sha256, rows, columns, profile) "
        "values (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (
            row["note_id"],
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
    conn.execute(
        "delete from app.tables where note_id = %s and id = %s", (table["note_id"], table["id"])
    )
    conn.execute(sql.SQL("drop table if exists {}").format(relation(table)))


def views_onto(conn: psycopg.Connection[Any], table: dict[str, Any]) -> list[tuple[str, str]]:
    """Every view onto an uploaded table, as (schema, view): the inputs of run and ask schemas."""
    found = conn.execute(
        "select distinct n.nspname, v.relname from pg_depend d "
        "join pg_rewrite w on w.oid = d.objid "
        "join pg_class v on v.oid = w.ev_class and v.relkind = 'v' "
        "join pg_namespace n on n.oid = v.relnamespace "
        "where d.refobjid = to_regclass(format('%%I.%%I', %s::text, %s::text)) "
        "and v.oid <> d.refobjid",
        (home_of(table["note_id"]), table["name"]),
    ).fetchall()
    return [(schema, view) for schema, view in found]


def make_view(conn: psycopg.Connection[Any], schema: str, view: str, home: str, table: str) -> None:
    """A view onto an uploaded table that the runner may read: how a run or an ask sees an input.
    `home` is the schema that holds it."""
    made = sql.Identifier(schema, view)
    conn.execute(
        sql.SQL("create view {} as select * from {}").format(made, sql.Identifier(home, table))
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
    columns = sql.SQL(", ").join(
        sql.SQL("{}::text").format(sql.Identifier(c["name"])) for c in table["columns"]
    )
    rows = conn.execute(
        sql.SQL("select {} from {} limit {}").format(columns, relation(table), limit)
    )
    return table["rows"], [list(r) for r in rows.fetchall()]


def _dicts(cursor: psycopg.Cursor[Any]) -> list[dict[str, Any]]:
    names = [d.name for d in cursor.description or []]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
