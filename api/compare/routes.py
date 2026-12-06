# The comparison API: HTTP only. Run the note on the tables as they are now, and the rows only one
# side of a comparison has.
from typing import Any

from fastapi import APIRouter, Query

from api import db, settings
from api.compare import reading, rerun
from api.errors import AppError
from api.notes import store as notes
from api.tables.schema import Rows

router = APIRouter(prefix="/api/notes")
NOT_FOUND = "That note is not here. It may have been deleted."


@router.post("/{note_id}/run")
def run(note_id: str) -> dict[str, Any]:
    """Answers when the run is done. The page reads the note meanwhile, as for any ask."""
    with db.connection() as conn:
        if not notes.exists(conn, note_id):
            raise AppError("not_found", NOT_FOUND)
    return rerun.run_now(note_id)


@router.get("/{note_id}/compare/{output_id}")
def rows_only_in(
    note_id: str,
    output_id: str,
    side: str = Query(pattern="^(before|after)$"),
    limit: int = Query(settings.PREVIEW_ROWS, ge=1, le=settings.PREVIEW_ROWS),
) -> Rows:
    """The draft's comparison if one waits, else the one the last Run made."""
    with db.connection() as conn:
        if not notes.exists(conn, note_id):
            raise AppError("not_found", NOT_FOUND)
    return reading.rows_only(note_id, output_id, side, limit)
