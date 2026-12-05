# Which version of the note the page is looking at, with its run, and which one Undo goes back to.
from dataclasses import dataclass
from typing import Any

import psycopg

from api.notes import store as notes
from api.notes.schema import Note
from api.runs import store


@dataclass
class Shown:
    version: int
    note: Note
    run_id: int | None
    status: str  # "building", "current" or "draft"


def of(conn: psycopg.Connection[Any], note_id: str) -> Shown | None:
    """The version being built if there is one, else the current one."""
    built = notes.building(conn, note_id)
    if built:
        return Shown(built[0], built[1], store.run_of_building(conn, note_id), "building")
    current = notes.current(conn, note_id)
    if current:
        return Shown(current[0], current[1], store.run_of_current(conn, note_id), "current")
    return None


def draft(conn: psycopg.Connection[Any], note_id: str) -> Shown | None:
    """The draft that waits, with its run, if there is one."""
    waiting = notes.building(conn, note_id, "draft")
    if waiting is None:
        return None
    return Shown(waiting[0], waiting[1], store.kept_run_of(conn, note_id, waiting[0]), "draft")


def previous(conn: psycopg.Connection[Any], note_id: str) -> int | None:
    """The newest older version whose run is still kept: the one Undo goes back to."""
    for n in notes.older(conn, note_id):
        if store.kept_run_of(conn, note_id, n) is not None:
            return n
    return None
