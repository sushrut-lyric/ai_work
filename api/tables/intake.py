# Adds uploaded files as tables: one result for each file, and one bad file never stops the others.
import hashlib
from typing import Any

import psycopg
from psycopg import sql

from api import settings
from api.tables import ingest, profile, store
from api.tables.readers import Rejected, read_file
from api.tables.schema import Table, UploadResult

HASH_CHARS = 12
REPLACE_IN_USE = "A step of the note reads this table, so it cannot be replaced."


def add_files(conn: psycopg.Connection[Any], files: list[tuple[str, bytes]]) -> list[UploadResult]:
    results = []
    for file_name, data in files:
        try:
            with conn.transaction():  # a failed file leaves nothing behind
                results.append(UploadResult(ok=True, table=_add_one(conn, file_name, data)))
        except Rejected as rejected:
            results.append(UploadResult(ok=False, file=file_name, reason=rejected.reason))
    return results


def _add_one(conn: psycopg.Connection[Any], file_name: str, data: bytes) -> Table:
    fill = store.database_fill(conn)
    if fill >= settings.UPLOAD_REFUSE_AT:
        raise Rejected(
            f"The database is {fill:.0%} full. Delete a table you do not need, then try again."
        )
    labels, rows = read_file(file_name, data)
    label = file_name.rsplit(".", 1)[0]
    name = ingest.sql_name(label, "table")
    existing = store.get_by_name(conn, name)
    if existing:
        try:
            store.delete(conn, existing)  # the same file name again replaces the table
        except psycopg.errors.DependentObjectsStillExist:
            # A kept run holds a view on the table, as in the delete route
            raise Rejected(REPLACE_IN_USE) from None
    elif store.count(conn) >= settings.MAX_TABLES:
        raise Rejected(
            f"There are already {settings.MAX_TABLES} tables, the limit. Delete one to add another."
        )
    names = ingest.sql_names(labels)
    types = ingest.load(conn, name, names, rows)
    columns = [
        {"name": n, "label": lab, "type": t} for n, lab, t in zip(names, labels, types, strict=True)
    ]
    digest = hashlib.sha256(data).hexdigest()
    row = {
        "id": f"t_{name}",
        "name": name,
        "label": label,
        "file_name": file_name,
        "sha256": digest,
        "rows": len(rows),
        "columns": columns,
    }
    described = profile.profile(conn, sql.Identifier("raw", name), columns)
    store.insert(conn, row, described)
    return as_table(row)


def as_table(row: dict[str, Any]) -> Table:
    return Table(
        id=row["id"],
        table=row["name"],
        name=row["label"],
        file=row["file_name"],
        rows=row["rows"],
        columns=row["columns"],
        hash=row["sha256"][:HASH_CHARS],
    )
