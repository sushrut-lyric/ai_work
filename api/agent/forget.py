# Deleting a note: its versions, runs, the tables of those runs, and its chat. Tables stay.
from api import db
from api.agent import store
from api.errors import AppError
from api.notes import store as notes
from api.runs import schemas
from api.runs import store as runs


def delete_note(note_id: str) -> None:
    with db.connection() as conn:
        if len(notes.list_notes(conn)) < 2:
            raise AppError("only_note", "This is the only note. Make another one first.")
        notes.delete_versions(conn, note_id)
        dropped = runs.delete_of(conn, note_id)
        store.delete_of(conn, note_id)
        notes.delete_note(conn, note_id)
    schemas.drop(dropped)
