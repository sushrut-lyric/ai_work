# Every SQL statement on app.notes and app.versions.
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from api.notes.schema import Note


def ensure(conn: psycopg.Connection[Any], note_id: str) -> None:
    conn.execute("insert into app.notes (id) values (%s) on conflict do nothing", (note_id,))


def current(conn: psycopg.Connection[Any], note_id: str) -> tuple[int, Note] | None:
    """The version number and the note of the current version, if there is one."""
    row = conn.execute(
        "select v.n, v.doc from app.notes n join app.versions v "
        "on v.note_id = n.id and v.n = n.current_version where n.id = %s",
        (note_id,),
    ).fetchone()
    return (row[0], Note.model_validate(row[1])) if row else None


def create_version(
    conn: psycopg.Connection[Any],
    note_id: str,
    note: Note,
    ask_id: int | None,
    status: str = "building",
) -> int:
    """A new version, building or drafting. A version number is never reused."""
    row = conn.execute(
        "insert into app.versions (note_id, n, doc, status, ask_id) "
        "select %s, coalesce(max(n), 0) + 1, %s, %s, %s "
        "from app.versions where note_id = %s returning n",
        (note_id, Jsonb(note.model_dump()), status, ask_id, note_id),
    ).fetchone()
    assert row is not None
    return int(row[0])


def make_current(conn: psycopg.Connection[Any], note_id: str, n: int) -> None:
    conn.execute(
        "update app.versions set status = 'old' where note_id = %s and status = 'current'",
        (note_id,),
    )
    conn.execute(
        "update app.versions set status = 'current' where note_id = %s and n = %s", (note_id, n)
    )
    conn.execute("update app.notes set current_version = %s where id = %s", (n, note_id))


def set_status(conn: psycopg.Connection[Any], note_id: str, n: int, status: str) -> None:
    conn.execute(
        "update app.versions set status = %s where note_id = %s and n = %s", (status, note_id, n)
    )


def building(
    conn: psycopg.Connection[Any], note_id: str, status: str = "building"
) -> tuple[int, Note] | None:
    """The version being built right now, if there is one. With status draft: the draft."""
    row = conn.execute(
        "select n, doc from app.versions where note_id = %s and status = %s "
        "order by n desc limit 1",
        (note_id, status),
    ).fetchone()
    return (row[0], Note.model_validate(row[1])) if row else None


def older(conn: psycopg.Connection[Any], note_id: str) -> list[int]:
    """Version numbers below the current one that were once good, newest first."""
    found = conn.execute(
        "select v.n from app.versions v join app.notes n on n.id = v.note_id "
        "where v.note_id = %s and v.status = 'old' and v.n < n.current_version order by v.n desc",
        (note_id,),
    ).fetchall()
    return [int(r[0]) for r in found]


def fail_building(conn: psycopg.Connection[Any]) -> None:
    """At startup: a version building or drafting when the service stopped did not finish."""
    conn.execute(
        "update app.versions set status = 'failed' where status in ('building', 'drafting')"
    )
