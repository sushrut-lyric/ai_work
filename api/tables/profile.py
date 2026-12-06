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
    common = _most_common(conn, relation, columns)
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
                "top": common.get(i, []),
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
    conn: psycopg.Connection[Any], relation: sql.Identifier, columns: list[dict[str, str]]
) -> dict[int, list[list[Any]]]:
    """The most common values of every column in one statement: one round trip, not one a column."""
    if not columns:
        return {}
    parts = [
        sql.SQL(
            "(select {i} as k, {c}::text as v, count(*) as n, "
            "row_number() over (order by count(*) desc, {c}::text) as o "
            "from {r} where {c} is not null group by {c} order by o limit {n})"
        ).format(
            i=sql.Literal(i),
            c=sql.Identifier(column["name"]),
            r=relation,
            n=sql.Literal(settings.COMMON_VALUES),
        )
        for i, column in enumerate(columns)
    ]
    found = conn.execute(sql.SQL(" union all ").join(parts)).fetchall()
    common: dict[int, list[list[Any]]] = {}
    for k, value, n, _ in sorted(found, key=lambda r: (r[0], r[3])):  # union all keeps no order
        common.setdefault(k, []).append([value, n])
    return common
