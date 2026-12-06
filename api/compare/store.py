# Every SQL statement on app.runs.compare: what a run was compared with, output by output.
from typing import Any

import psycopg
from psycopg.types.json import Jsonb


def compare_of(conn: psycopg.Connection[Any], run_id: int) -> dict[str, Any] | None:
    row = conn.execute("select compare from app.runs where id = %s", (run_id,)).fetchone()
    return row[0] if row else None


def set_compare(conn: psycopg.Connection[Any], run_id: int, compare: dict[str, Any]) -> None:
    conn.execute("update app.runs set compare = %s where id = %s", (Jsonb(compare), run_id))
