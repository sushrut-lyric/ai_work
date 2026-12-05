# Every SQL statement on app.notes and app.versions.
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from api.notes.schema import Note


def ensure(conn: psycopg.Connection[Any], note_id: str) -> None:
    conn.execute("insert into app.notes (id) values (%s) on conflict do nothing", (note_id,))


def exists(conn: psycopg.Connection[Any], note_id: str) -> bool:
    return conn.execute("select 1 from app.notes where id = %s", (note_id,)).fetchone() is not None


def list_notes(conn: psycopg.Connection[Any]) -> list[dict[str, Any]]:
    """Each note, oldest first, with the title of its current version, else of its plan."""
    found = conn.execute(
        "select n.id, coalesce(c.doc ->> 'title', p.doc ->> 'title') from app.notes n "
        "left join app.versions c on c.note_id = n.id and c.n = n.current_version "
        "left join app.versions p on p.note_id = n.id and p.status = 'plan' "
        "order by n.created_at, n.id"
    ).fetchall()
    return [{"id": i, "title": title} for i, title in found]


def create_note(conn: psycopg.Connection[Any]) -> str:
    """A new empty note, named n1, n2, ... An id is never reused while its note exists."""
    row = conn.execute(
        "insert into app.notes (id) select 'n' || (coalesce(max(substr(id, 2)::int), 0) + 1) "
        "from app.notes where id ~ '^n[0-9]+$' returning id"
    ).fetchone()
    assert row is not None
    return str(row[0])


def delete_versions(conn: psycopg.Connection[Any], note_id: str) -> None:
    """First when a note is deleted: a version points at the ask that made it."""
    conn.execute("delete from app.versions where note_id = %s", (note_id,))


def delete_note(conn: psycopg.Connection[Any], note_id: str) -> None:
    """Last when a note is deleted, after its versions, runs and asks."""
    conn.execute("delete from app.notes where id = %s", (note_id,))


def set_doc(conn: psycopg.Connection[Any], note_id: str, n: int, note: Note) -> None:
    """A name changed in place. Only for what is not SQL: a changed step is a new version."""
    conn.execute(
        "update app.versions set doc = %s where note_id = %s and n = %s",
        (Jsonb(note.model_dump()), note_id, n),
    )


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
    """One statement, so it is one trip to the database."""
    conn.execute(
        "with was as (update app.versions set status = 'old' "
        "where note_id = %(note)s and status = 'current' and n <> %(n)s), "
        "now as (update app.versions set status = 'current' "
        "where note_id = %(note)s and n = %(n)s) "
        "update app.notes set current_version = %(n)s where id = %(note)s",
        {"note": note_id, "n": n},
    )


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


def versions(conn: psycopg.Connection[Any], note_id: str) -> list[tuple[int, str, Note | None]]:
    """Each version that can still be shown, newest first. The note only where the page needs it."""
    found = conn.execute(
        "select n, status, case when status in ('building', 'current', 'draft', 'drafting', "
        "'plan') then doc end from app.versions where note_id = %s "
        "and status in ('building', 'current', 'old', 'draft', 'drafting', 'plan') "
        "order by n desc",
        (note_id,),
    ).fetchall()
    return [(int(n), status, Note.model_validate(doc) if doc else None) for n, status, doc in found]


def fail_building(conn: psycopg.Connection[Any]) -> None:
    """At startup: a version building or drafting when the service stopped did not finish."""
    conn.execute(
        "update app.versions set status = 'failed' where status in ('building', 'drafting')"
    )
