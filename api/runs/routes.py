# What a built note can show: the rows of a step, an output or a check, and the code of each output.
from typing import Any

import psycopg
from fastapi import APIRouter, Query, UploadFile

from api import db, settings
from api.errors import AppError
from api.notes import store as notes
from api.notes.code import query_of
from api.notes.schema import Note
from api.runs import rows, shown, store
from api.tables import intake
from api.tables import store as tables
from api.tables.schema import Rows, UploadResult

router = APIRouter(prefix="/api/notes")
held = APIRouter(prefix="/api/tables")  # upload and delete: only the runs know who reads a table
NO_NOTE = "There is no note yet. Say what you need and the agent builds one."
NO_ROWS = "This step has no rows yet. It has not run."
NO_TABLE = "That table is not here. It may have been deleted."


def _known(note_id: str) -> None:
    with db.connection() as conn:
        if not notes.exists(conn, note_id):
            raise AppError("not_found", "That note is not here. It may have been deleted.")


@held.post("")
def upload(files: list[UploadFile]) -> list[UploadResult]:
    # One byte more than the limit is read, so a file over it is seen but never held whole.
    payload = [(f.filename or "file", f.file.read(settings.MAX_FILE_BYTES + 1)) for f in files]
    with db.connection() as conn:
        return intake.add_files(conn, payload, lambda name: store.running_reads(conn, name))


@held.delete("/{table_id}")
def delete_table(table_id: str) -> dict[str, bool]:
    try:
        with db.connection() as conn:
            table = tables.get(conn, table_id)
            if table is None:
                raise AppError("not_found", NO_TABLE)
            tables.delete(conn, table)
    except psycopg.errors.DependentObjectsStillExist:
        raise AppError("table_in_use", _in_use(table_id.removeprefix("t_"))) from None
    return {"ok": True}


def _in_use(table: str) -> str:
    """Which note reads the table: a kept run of it holds a view on it."""
    with db.connection() as conn:
        readers = set(store.notes_reading(conn, table))
        titles = [n["title"] or n["id"] for n in notes.list_notes(conn) if n["id"] in readers]
    named = ", ".join(f'"{t}"' for t in titles) or "A note"
    return f"{named} reads this table, so it cannot be deleted."


@router.get("/{note_id}/rows/{element}")
def element_rows(
    note_id: str,
    element: str,
    limit: int = Query(settings.PREVIEW_ROWS, ge=1, le=settings.PREVIEW_ROWS),
) -> Rows:
    _known(note_id)
    with db.connection() as conn:
        both = shown.load(conn, note_id)
        found = _holding(shown.pick_draft(both), element) or shown.pick(both)
        if found is None or found.run_id is None:
            raise AppError("not_found", NO_NOTE)
        ran_all = store.state_of(conn, found.run_id)
        check = next((c for c in found.note.checks if c.id == element), None)
        if check:
            return rows.of_check(found.run_id, ran_all["checks"].get(check.id), check, limit)
        # An output is the table of its step
        step = next((o.step for o in found.note.outputs if o.id == element), element)
        ran = ran_all["steps"].get(step)
        if ran is None or ran["state"] not in ("ran", "reused"):
            raise AppError("not_found", NO_ROWS)
        return rows.read(conn, found.run_id, ran, limit)


@router.get("/{note_id}/code")
def code(note_id: str) -> list[dict[str, Any]]:
    _known(note_id)
    with db.connection() as conn:
        found = shown.of(conn, note_id)
        if found is None or found.run_id is None:
            raise AppError("not_found", NO_NOTE)
        ran = store.state_of(conn, found.run_id)["steps"]
    by_table = {s.table: s.id for s in found.note.steps}
    reads = {sid: [by_table[t] for t in r["reads"] if t in by_table] for sid, r in ran.items()}
    return [
        {"output": o.id, "table": _table_of(found.note, o.step)} | query_of(found.note, o.id, reads)
        for o in found.note.outputs
    ]


def _holding(found: shown.Shown | None, element: str) -> shown.Shown | None:
    """The draft, when it has this card. A card the draft deleted is read from the current run."""
    if found is None or found.run_id is None:
        return None
    note = found.note
    ids = {s.id for s in note.steps} | {o.id for o in note.outputs} | {c.id for c in note.checks}
    return found if element in ids else None


def _table_of(note: Note, step_id: str) -> str:
    return next(s.table for s in note.steps if s.id == step_id)
