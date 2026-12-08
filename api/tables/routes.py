# A note's tables over HTTP: list and preview. Upload, delete and Undo are in runs/routes.py: runs
# hold tables, so only they know whether one can be replaced or deleted.
from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from api import db, settings
from api.errors import AppError
from api.tables import intake, reading, store
from api.tables import lens as lenses
from api.tables.schema import Rows, Table

router = APIRouter(prefix="/api/notes")
NOT_FOUND = "That table is not here. It may have been deleted."


@router.get("/{note_id}/tables")
def list_tables(note_id: str) -> list[Table]:
    with db.connection() as conn:
        return [intake.as_table(row) for row in store.list_tables(conn, note_id)]


@router.get("/{note_id}/tables/{table_id}/rows")
def rows(
    note_id: str,
    table_id: str,
    limit: int = Query(settings.PREVIEW_ROWS, ge=1, le=settings.PREVIEW_ROWS),
    sort: str | None = None,
    filter: str | None = None,
    any: bool = False,
) -> Rows:
    """The first rows of an input. A sort and a filter are a lens: nothing is saved."""
    lens = lenses.from_query(sort, filter, any)
    with db.connection() as conn:
        table = _table(conn, note_id, table_id)
        relation = store.relation(table)
        return reading.read(conn, relation, table["columns"], table["rows"], lens, limit)


@router.get("/{note_id}/tables/{table_id}/rows.csv")
def rows_csv(
    note_id: str,
    table_id: str,
    sort: str | None = None,
    filter: str | None = None,
    any: bool = False,
    cols: str | None = None,
) -> StreamingResponse:
    """Every row of an input that passes the lens, the columns shown, as a file."""
    lens = lenses.from_query(sort, filter, any)
    with db.connection() as conn:
        table = _table(conn, note_id, table_id)
    relation = store.relation(table)
    shown = [c for c in (cols or "").split(",") if c]
    cut, lines = reading.download(relation, table["columns"], lens, shown)
    return csv_response(table["label"] or table["name"], cut, lines)


def csv_response(name: str, cut: bool, lines: Any) -> StreamingResponse:
    safe = "".join(ch if ch.isalnum() or ch in " ._-" else "_" for ch in name) or "rows"
    headers = {
        "Content-Disposition": f'attachment; filename="{safe}.csv"',
        "X-Rows-Cut": "true" if cut else "false",
    }
    return StreamingResponse(lines, media_type="text/csv", headers=headers)


def _table(conn: Any, note_id: str, table_id: str) -> dict[str, Any]:
    table = store.get(conn, note_id, table_id)
    if table is None:
        raise AppError("not_found", NOT_FOUND)
    return table
