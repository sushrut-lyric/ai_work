# Adds uploaded files as tables: one result for each file, and one bad file never stops the others.
import hashlib
from collections.abc import Callable
from typing import Any

import psycopg
from psycopg import sql

from api import settings
from api.tables import ingest, profile, store
from api.tables.readers import Rejected, read_file
from api.tables.schema import Table, UploadResult

HASH_CHARS = 12
REPLACE_RUNNING = "A run is reading this table right now. Upload it again when the run is done."
REPLACE_IN_USE = "Something still reads this table, so it cannot be replaced."


def add_files(
    conn: psycopg.Connection[Any],
    note_id: str,
    files: list[tuple[str, bytes]],
    running: Callable[[str], bool] = lambda _: False,  # a run reads this table right now
) -> list[UploadResult]:
    results = []
    store.purge(conn, note_id)  # a table deleted before is past Undo once the note changes again
    for file_name, data in files:
        try:
            with conn.transaction():  # a failed file leaves nothing behind
                table, replaced = _add_one(conn, note_id, file_name, data, running)
                results.append(UploadResult(ok=True, table=table, replaced=replaced))
        except Rejected as rejected:
            results.append(UploadResult(ok=False, file=file_name, reason=rejected.reason))
    return results


def _add_one(
    conn: psycopg.Connection[Any],
    note_id: str,
    file_name: str,
    data: bytes,
    running: Callable[[str], bool],
) -> tuple[Table, bool]:
    fill = store.database_fill(conn)
    if fill >= settings.UPLOAD_REFUSE_AT:
        raise Rejected(
            f"The database is {fill:.0%} full. Delete a table you do not need, then try again."
        )
    labels, rows = read_file(file_name, data)
    label = file_name.rsplit(".", 1)[0]
    name = ingest.sql_name(label, "table")
    existing = store.get_by_name(conn, note_id, name)
    views: list[tuple[str, str]] = []
    if existing:
        views = _let_go(conn, existing, running)
    elif store.count(conn, note_id) >= settings.MAX_TABLES:
        raise Rejected(
            f"This note has {settings.MAX_TABLES} tables, the limit. Delete one to add another."
        )
    names = ingest.sql_names(labels)
    home = store.home_of(note_id)
    types = ingest.load(conn, home, name, names, rows)
    columns = [
        {"name": n, "label": lab, "type": t} for n, lab, t in zip(names, labels, types, strict=True)
    ]
    digest = hashlib.sha256(data).hexdigest()
    row = {
        "note_id": note_id,
        "id": f"t_{name}",
        "name": name,
        "label": label,
        "file_name": file_name,
        "sha256": digest,
        "rows": len(rows),
        "columns": columns,
    }
    described = profile.profile(conn, sql.Identifier(home, name), columns)
    store.insert(conn, row, described)
    for schema, view in views:  # kept runs read the new rows from now on: they are out of date
        store.make_view(conn, schema, view, home, name)
    return as_table(row), existing is not None


def _let_go(
    conn: psycopg.Connection[Any], existing: dict[str, Any], running: Callable[[str], bool]
) -> list[tuple[str, str]]:
    """Frees a table to be replaced: the views of kept runs onto it go, to be made again on the
    new rows. A run's step tables are tables, so its result and the comparison stay."""
    if running(existing["name"]):
        raise Rejected(REPLACE_RUNNING)
    views = store.views_onto(conn, existing)
    for schema, view in views:
        store.drop_view(conn, schema, view)
    try:
        store.delete(conn, existing)  # the same file name again replaces the table
    except psycopg.errors.DependentObjectsStillExist:
        raise Rejected(REPLACE_IN_USE) from None
    return views


def as_table(row: dict[str, Any]) -> Table:
    return Table(
        id=row["id"],
        table=row["name"],
        name=row["label"],
        file=row["file_name"],
        rows=row["rows"],
        columns=row["columns"],
        hash=row["sha256"][:HASH_CHARS],
        home=store.home_of(row["note_id"]),
    )
