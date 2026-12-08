# What a built note can show: the rows of a step, an output or a check, and the code of each output.
from typing import Any

from fastapi import APIRouter, Query, UploadFile
from fastapi.responses import StreamingResponse
from psycopg import sql

from api import db, settings
from api.errors import AppError
from api.notes import store as notes
from api.notes.code import query_of
from api.notes.schema import Note
from api.runs import profiles, rows, shown, store
from api.tables import intake, reading
from api.tables import lens as lenses
from api.tables import store as tables
from api.tables.routes import csv_response
from api.tables.schema import Rows, UploadResult

router = APIRouter(prefix="/api/notes")
held = APIRouter(prefix="/api/notes")  # upload and delete: only the runs know who reads a table
NO_NOTE = "There is no note yet. Say what you need and the agent builds one."
NO_ROWS = "This step has no rows yet. It has not run."
NO_TABLE = "That table is not here. It may have been deleted."


def _known(note_id: str) -> None:
    with db.connection() as conn:
        if not notes.exists(conn, note_id):
            raise AppError("not_found", "That note is not here. It may have been deleted.")


@held.post("/{note_id}/tables")
def upload(note_id: str, files: list[UploadFile]) -> list[UploadResult]:
    _known(note_id)
    # One byte more than the limit is read, so a file over it is seen but never held whole.
    payload = [(f.filename or "file", f.file.read(settings.MAX_FILE_BYTES + 1)) for f in files]
    with db.connection() as conn:
        reads = lambda name: store.running_reads(conn, note_id, name)  # noqa: E731
        return intake.add_files(conn, note_id, payload, reads)


@held.delete("/{note_id}/tables/{table_id}")
def delete_table(note_id: str, table_id: str) -> dict[str, bool]:
    """Hidden at once, dropped when the note's tables change next: Undo can bring it back."""
    with db.connection() as conn:
        tables.purge(conn, note_id)
        table = tables.get(conn, note_id, table_id)
        if table is None:
            raise AppError("not_found", NO_TABLE)
        views = tables.views_onto(conn, table)
        held_by = [int(s.removeprefix("r_")) for s, _ in views if s.startswith("r_")]
        if held_by:
            raise AppError("table_in_use", _in_use(store.versions_of_runs(conn, held_by)))
        tables.set_gone(conn, table, True)
    return {"ok": True}


@held.post("/{note_id}/tables/{table_id}/restore")
def restore_table(note_id: str, table_id: str) -> dict[str, bool]:
    """Undo of a delete, while the table is only hidden."""
    with db.connection() as conn:
        table = tables.get(conn, note_id, table_id, gone=True)
        if table is None:
            raise AppError("not_found", "That table cannot come back now.")
        tables.set_gone(conn, table, False)
    return {"ok": True}


def _in_use(versions: list[int]) -> str:
    """Which versions read the table: a kept run of each holds a view on it."""
    if len(versions) == 1:
        return f"Version {versions[0]} reads this table, so it cannot be deleted."
    named = ", ".join(str(v) for v in versions[:-1]) + f" and {versions[-1]}"
    return f"Versions {named} read this table, kept for Undo, so it cannot be deleted."


# Before the rows call, whose {element} would take "o1.csv" whole
@router.get("/{note_id}/rows/{element}.csv")
def element_rows_csv(
    note_id: str,
    element: str,
    sort: str | None = None,
    filter: str | None = None,
    any: bool = False,
    cols: str | None = None,
) -> StreamingResponse:
    """Every row of a step or an output that passes the lens, the columns shown, as a file."""
    lens = lenses.from_query(sort, filter, any)
    _known(note_id)
    with db.connection() as conn:
        found, run_id, ran_all = _shown_run(conn, note_id, element)
        ran = _ran(found, ran_all, element)
    relation = sql.Identifier(f"r_{run_id}", ran["table"])
    shown_cols = [c for c in (cols or "").split(",") if c]
    cut, lines = reading.download(relation, ran["columns"], lens, shown_cols)
    return csv_response(_name_of(found.note, element), cut, lines)


@router.get("/{note_id}/rows/{element}")
def element_rows(
    note_id: str,
    element: str,
    limit: int = Query(settings.PREVIEW_ROWS, ge=1, le=settings.PREVIEW_ROWS),
    sort: str | None = None,
    filter: str | None = None,
    any: bool = False,
) -> Rows:
    lens = lenses.from_query(sort, filter, any)
    _known(note_id)
    with db.connection() as conn:
        found, run_id, ran_all = _shown_run(conn, note_id, element)
        check = next((c for c in found.note.checks if c.id == element), None)
        if check:
            return rows.of_check(run_id, ran_all["checks"].get(check.id), check, limit)
        return rows.read(conn, run_id, _ran(found, ran_all, element), limit, lens)


def _shown_run(conn: Any, note_id: str, element: str) -> tuple[shown.Shown, int, dict[str, Any]]:
    found = shown.for_element(shown.load(conn, note_id), element)
    if found is None or found.run_id is None:
        raise AppError("not_found", NO_NOTE)
    return found, found.run_id, store.state_of(conn, found.run_id)


def _ran(found: shown.Shown, ran_all: dict[str, Any], element: str) -> dict[str, Any]:
    ran: dict[str, Any] | None = ran_all["steps"].get(shown.step_of(found.note, element))
    if ran is None or ran["state"] not in ("ran", "reused"):
        raise AppError("not_found", NO_ROWS)
    return ran


def _name_of(note: Note, element: str) -> str:
    out = next((o.name for o in note.outputs if o.id == element), None)
    return out or next((s.title for s in note.steps if s.id == element), element)


@router.get("/{note_id}/profile/{element}")
def element_profile(note_id: str, element: str) -> list[dict[str, Any]]:
    """Each column of an input, or of a step's table in the run the page shows."""
    _known(note_id)
    return profiles.of_element(note_id, element)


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


def _table_of(note: Note, step_id: str) -> str:
    return next(s.table for s in note.steps if s.id == step_id)
