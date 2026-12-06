# Every SQL statement on app.notes.visuals: the forms of a note's visuals, outside its versions.
from typing import Any

import psycopg
from psycopg.types.json import Jsonb


def visuals_of(conn: psycopg.Connection[Any], note_id: str) -> list[dict[str, Any]]:
    row = conn.execute("select visuals from app.notes where id = %s", (note_id,)).fetchone()
    return list(row[0]) if row else []


def set_visuals(conn: psycopg.Connection[Any], note_id: str, visuals: list[dict[str, Any]]) -> None:
    conn.execute("update app.notes set visuals = %s where id = %s", (Jsonb(visuals), note_id))
