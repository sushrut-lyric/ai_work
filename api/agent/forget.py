# Deleting a note, or clearing it: its versions, runs, the tables of those runs, its chat and its
# uploaded tables. Clearing keeps the note and its name.
from api import db
from api.agent import store
from api.errors import AppError
from api.notes import store as notes
from api.runs import schemas
from api.runs import store as runs
from api.tables import store as tables


def delete_note(note_id: str) -> None:
    with db.connection() as conn:
        if len(notes.list_notes(conn)) < 2:
            raise AppError("only_note", "This is the only note. Make another one first.")
        notes.delete_versions(conn, note_id)
        dropped = runs.delete_of(conn, note_id)
        store.delete_of(conn, note_id)
        tables.drop_note(conn, note_id)
        notes.delete_note(conn, note_id)
    schemas.drop(dropped)


def clear_note(note_id: str) -> None:
    """An empty note with its name, as a new one is, ready for tables again."""
    with db.connection() as conn:
        notes.delete_versions(conn, note_id)
        dropped = runs.delete_of(conn, note_id)
        store.delete_of(conn, note_id)
        tables.drop_note(conn, note_id)
        notes.empty(conn, note_id)
    schemas.drop(dropped)
