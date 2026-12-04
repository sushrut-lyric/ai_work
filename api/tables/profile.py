# Describes each column of a loaded table: empty cells, distinct, smallest, largest, most common.
from typing import Any

import psycopg
from psycopg import sql

from api import settings


def profile(
    conn: psycopg.Connection[Any], relation: sql.Identifier, columns: list[dict[str, str]]
) -> list[dict[str, Any]]:
    """One entry for each column. Everything is worked out in Postgres, nothing by the model."""
    counts = conn.execute(
        sql.SQL("select {} from {}").format(
            sql.SQL(", ").join([sql.SQL("count(*)")] + [_summary(c) for c in columns]), relation
        )
    ).fetchone()
    assert counts is not None
    rows = counts[0]
    result = []
    for i, column in enumerate(columns):
        nulls, distinct, smallest, largest = counts[1 + i * 4 : 5 + i * 4]
        result.append(
            {
                "name": column["name"],
                "type": column["type"],
                "rows": rows,
                "nulls": nulls,
                "distinct": distinct,
                "min": smallest,
                "max": largest,
                "top": _most_common(conn, relation, column["name"]),
            }
        )
    return result


def _summary(column: dict[str, str]) -> sql.Composable:
    col = sql.Identifier(column["name"])
    # min and max do not exist for boolean, so it is read as text.
    value = sql.SQL("{}::text").format(col) if column["type"] == "boolean" else col
    return sql.SQL(
        "count(*) filter (where {c} is null), count(distinct {c}), min({v})::text, max({v})::text"
    ).format(c=col, v=value)


def _most_common(
    conn: psycopg.Connection[Any], relation: sql.Identifier, name: str
) -> list[list[Any]]:
    col = sql.Identifier(name)
    found = conn.execute(
        sql.SQL(
            "select {c}::text, count(*) from {r} where {c} is not null "
            "group by {c} order by count(*) desc, {c}::text limit {n}"
        ).format(c=col, r=relation, n=sql.Literal(settings.COMMON_VALUES))
    ).fetchall()
    return [[value, count] for value, count in found]
