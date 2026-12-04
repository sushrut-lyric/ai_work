# The tables API: HTTP only. Each route reads the request, calls one function, shapes the answer.
import psycopg
from fastapi import APIRouter, Query, UploadFile

from api import db, settings
from api.errors import AppError
from api.tables import intake, store
from api.tables.schema import RowColumn, Rows, Table, UploadResult

router = APIRouter(prefix="/api/tables")
NOT_FOUND = "That table is not here. It may have been deleted."
IN_USE = "A step of the note reads this table, so it cannot be deleted."


@router.post("")
def upload(files: list[UploadFile]) -> list[UploadResult]:
    # One byte more than the limit is read, so a file over it is seen but never held whole.
    payload = [(f.filename or "file", f.file.read(settings.MAX_FILE_BYTES + 1)) for f in files]
    with db.connection() as conn:
        return intake.add_files(conn, payload)


@router.get("")
def list_tables() -> list[Table]:
    with db.connection() as conn:
        return [intake.as_table(row) for row in store.list_tables(conn)]


@router.delete("/{table_id}")
def delete_table(table_id: str) -> dict[str, bool]:
    with db.connection() as conn:
        table = store.get(conn, table_id)
        if table is None:
            raise AppError("not_found", NOT_FOUND)
        try:
            store.delete(conn, table)
        except psycopg.errors.DependentObjectsStillExist:
            # A kept run holds a view on the table: a step of the note reads it
            raise AppError("table_in_use", IN_USE) from None
    return {"ok": True}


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
