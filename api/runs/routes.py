# What a built note can show: the rows of a step, an output or a check, and the code of each output.
from typing import Any

from fastapi import APIRouter, Query

from api import db, settings
from api.errors import AppError
from api.notes.code import query_of
from api.notes.schema import Note
from api.runs import rows, shown, store
from api.tables.schema import Rows

router = APIRouter(prefix="/api/notes")
NO_NOTE = "There is no note yet. Say what you need and the agent builds one."
NO_ROWS = "This step has no rows yet. It has not run."


def _known(note_id: str) -> None:
    if note_id != settings.NOTE_ID:
        raise AppError("not_found", "That note is not here.")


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
