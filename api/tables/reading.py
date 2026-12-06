# A table under the page through a lens: the first rows that pass, and the CSV of all of them.
import csv
import io
from collections.abc import Iterator
from typing import Any

import psycopg
from psycopg import sql

from api import db, settings
from api.tables import lens as lenses
from api.tables.schema import RowColumn, Rows

CSV_BATCH = 2_000  # rows read from the database, and written, at a time


def read(
    conn: psycopg.Connection[Any],
    relation: sql.Composable,
    columns: list[dict[str, Any]],
    total: int,
    lens: lenses.Lens,
    limit: int,
) -> Rows:
    """`total` is every row of the table. With a filter it becomes how many pass."""
    _timeout(conn)
    query, params = lenses.select_of(relation, columns, lens, limit)
    found = conn.execute(query, params).fetchall()
    if lens.filter.rules:
        counted, counted_params = lenses.count_of(relation, columns, lens.filter)
        row = conn.execute(counted, counted_params).fetchone()
        total = row[0] if row else 0
    return Rows(
        total=total,
        columns=[RowColumn(name=c["name"], type=c["type"]) for c in columns],
        rows=[list(r) for r in found],
    )


def download(
    relation: sql.Composable, columns: list[dict[str, Any]], lens: lenses.Lens, shown: list[str]
) -> tuple[bool, Iterator[bytes]]:
    """Whether the file stops at DOWNLOAD_MAX, and its lines. The lens is checked before the
    first line, so a bad one is refused rather than sent as a broken file."""
    query, params = lenses.select_of(relation, columns, lens, settings.DOWNLOAD_MAX, shown or None)
    counted, counted_params = lenses.count_of(relation, columns, lens.filter)
    with db.connection() as conn:
        _timeout(conn)
        row = conn.execute(counted, counted_params).fetchone()
    cut = (row[0] if row else 0) > settings.DOWNLOAD_MAX
    names = shown or [c["name"] for c in columns]
    return cut, _lines(query, params, names)


def _lines(query: sql.Composed, params: list[str], names: list[str]) -> Iterator[bytes]:
    with db.connection() as conn:
        _timeout(conn)
        with conn.cursor(name="download") as cursor:
            cursor.itersize = CSV_BATCH
            cursor.execute(query, params)
            yield _csv([names])
            while batch := cursor.fetchmany(CSV_BATCH):
                yield _csv(batch)


def _csv(rows: list[Any]) -> bytes:
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    return out.getvalue().encode()


def _timeout(conn: psycopg.Connection[Any]) -> None:
    """A filter on millions of rows is stopped like any statement. Put back when the block ends."""
    conn.execute(
        sql.SQL("set local statement_timeout = {}").format(
            sql.Literal(settings.STATEMENT_TIMEOUT_MS)
        )
    )
