# The rows only one side of a stored comparison has: the draft's if one waits, else the last Run's.
from typing import Any

from api import db
from api.compare import compare
from api.errors import AppError
from api.notes.schema import Note
from api.runs import shown
from api.runs import store as runs
from api.tables.schema import Rows

NOT_COMPARED = "This output has no comparison. A draft or a Run on new data makes one."


def rows_only(note_id: str, output_id: str, side: str, limit: int) -> Rows:
    with db.connection() as conn:
        found = shown.load(conn, note_id)
        held = shown.pick_draft(found) or shown.pick(found)
        stored = _stored(found, held.run_id if held else None)
        if held is None or held.run_id is None or stored is None:
            raise AppError("not_found", NOT_COMPARED)
        against = stored["against"]
        before = _note_of_run(found, against)
        states = runs.states_of(conn, [against, held.run_id])
    b = _step_of(before, output_id, states[against])
    a = _step_of(held.note, output_id, states[held.run_id])
    if output_id not in stored["outputs"] or b is None or a is None:
        raise AppError("not_found", NOT_COMPARED)
    return compare.rows_only_in((against, b), (held.run_id, a), side, limit)


def _stored(found: shown.Found, run_id: int | None) -> dict[str, Any] | None:
    return next((r["compare"] for r in found.runs if r["id"] == run_id), None)


def _note_of_run(found: shown.Found, run_id: int) -> Note | None:
    version = next((r["version"] for r in found.runs if r["id"] == run_id), None)
    return next((doc for n, _, doc in found.versions if n == version), None)


def _step_of(note: Note | None, output_id: str, run: dict[str, Any]) -> dict[str, Any] | None:
    output = next((o for o in note.outputs if o.id == output_id), None) if note else None
    return run["steps"].get(output.step) if output else None
