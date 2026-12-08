# Names a table and its columns, then loads its rows into the note's schema, typed by Postgres.
import re
import unicodedata
from typing import Any

import psycopg
from psycopg import sql

NAME_LIMIT = 55  # Postgres keeps 63 bytes; room is left for _2 style suffixes

# One test for each type, run in Postgres on the text that was loaded. Leading zeros keep a
# value as text, so an id like 007 stays 007.
INTEGER = r"^-?(0|[1-9][0-9]*)$"
DECIMAL = r"^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$"
DATE = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"
BOOLEAN = r"^(true|false)$"


def sql_name(text: str, fallback: str) -> str:
    """Lower snake case, letters and digits only, never starting with a digit."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    name = re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_")[:NAME_LIMIT].strip("_")
    if not name:
        return fallback
    return f"col_{name}" if name[0].isdigit() else name


def sql_names(labels: list[str]) -> list[str]:
    """One SQL-safe name for each header label. Blanks are col_7, repeats are rate_2."""
    names: list[str] = []
    for position, label in enumerate(labels, start=1):
        base = sql_name(label, f"col_{position}")
        name, copy = base, 1
        while name in names:
            copy += 1
            name = f"{base}_{copy}"
        names.append(name)
    return names


def load(
    conn: psycopg.Connection[Any],
    home: str,
    table: str,
    names: list[str],
    rows: list[list[str | None]],
) -> list[str]:
    """Creates <home>.<table> from the rows and returns the type of each column."""
    conn.execute(sql.SQL("create schema if not exists {}").format(sql.Identifier(home)))
    staging = sql.Identifier(home, f"_stage_{table}")
    target = sql.Identifier(home, table)
    columns = sql.SQL(", ").join(sql.Identifier(n) for n in names)
    conn.execute(
        sql.SQL("create table {} ({})").format(
            staging, sql.SQL(", ").join(sql.SQL("{} text").format(sql.Identifier(n)) for n in names)
        )
    )
    with conn.cursor().copy(sql.SQL("copy {} ({}) from stdin").format(staging, columns)) as copy:
        for row in rows:
            copy.write_row(row)
    types = _infer(conn, staging, names)
    casts = sql.SQL(", ").join(_cast(n, t) for n, t in zip(names, types, strict=True))
    conn.execute(sql.SQL("create table {} as select {} from {}").format(target, casts, staging))
    conn.execute(sql.SQL("drop table {}").format(staging))
    return types


def _infer(conn: psycopg.Connection[Any], staging: sql.Identifier, names: list[str]) -> list[str]:
    """Asks Postgres, in one scan, which columns hold only integers, decimals, dates or booleans."""
    checks = []
    for name in names:
        col = sql.Identifier(name)
        for pattern, extra in (
            (INTEGER, "bigint"),
            (DECIMAL, "numeric"),
            (DATE, "date"),
            (BOOLEAN, ""),
        ):
            test = sql.SQL("coalesce(bool_and({c} ~ {p}), false)").format(
                c=col if pattern != BOOLEAN else sql.SQL("lower({})").format(col),
                p=sql.Literal(pattern),
            )
            if extra:
                test = sql.SQL("({t} and bool_and(pg_input_is_valid({c}, {x})))").format(
                    t=test, c=col, x=sql.Literal(extra)
                )
            checks.append(test)
    row = conn.execute(
        sql.SQL("select {} from {}").format(sql.SQL(", ").join(checks), staging)
    ).fetchone()
    assert row is not None
    types = []
    for i in range(len(names)):
        is_int, is_dec, is_date, is_bool = row[i * 4 : i * 4 + 4]
        types.append(
            "integer"
            if is_int
            else "decimal"
            if is_dec
            else "date"
            if is_date
            else "boolean"
            if is_bool
            else "text"
        )
    return types


def _cast(name: str, kind: str) -> sql.Composable:
    col = sql.Identifier(name)
    cast = {"integer": "bigint", "decimal": "numeric", "date": "date", "boolean": "boolean"}
    if kind == "text":
        return col
    source = sql.SQL("lower({})").format(col) if kind == "boolean" else col
    return sql.SQL("{}::{} as {}").format(source, sql.SQL(cast[kind]), col)
