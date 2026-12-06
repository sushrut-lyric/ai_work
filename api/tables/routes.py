# The tables API: HTTP only. List and preview. Upload and delete are in runs/routes.py: runs hold
# tables, so only they know whether one can be replaced or deleted.
from fastapi import APIRouter, Query

from api import db, settings
from api.errors import AppError
from api.tables import intake, store
from api.tables.schema import RowColumn, Rows, Table

router = APIRouter(prefix="/api/tables")
NOT_FOUND = "That table is not here. It may have been deleted."


@router.get("")
def list_tables() -> list[Table]:
    with db.connection() as conn:
        return [intake.as_table(row) for row in store.list_tables(conn)]


@router.get("/{table_id}/rows")
def rows(
    table_id: str, limit: int = Query(settings.PREVIEW_ROWS, ge=1, le=settings.PREVIEW_ROWS)
) -> Rows:
    with db.connection() as conn:
        table = store.get(conn, table_id)
        if table is None:
            raise AppError("not_found", NOT_FOUND)
        total, found = store.preview(conn, table, limit)
    columns = [RowColumn(name=c["name"], type=c["type"]) for c in table["columns"]]
    return Rows(total=total, columns=columns, rows=found)
