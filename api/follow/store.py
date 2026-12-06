# SQL on the two columns phase 4 adds to app.run_steps: what a step carries, and what it left out.
# Kept here, not in runs/store.py, so the runs folder stays as it was: only follow reads them.
from typing import Any

import psycopg
from psycopg.types.json import Jsonb


def carries_of(conn: psycopg.Connection[Any], run_id: int) -> dict[str, dict[str, Any] | None]:
    """By step id: what it carries, or None before it was first worked out."""
    found = conn.execute(
        "select step_id, carries from app.run_steps where run_id = %s", (run_id,)
    ).fetchall()
    return {step: carried for step, carried in found}


def set_carries(conn: psycopg.Connection[Any], run_id: int, found: dict[str, Any]) -> None:
    for step, carried in found.items():
        conn.execute(
            "update app.run_steps set carries = %s where run_id = %s and step_id = %s",
            (Jsonb(carried), run_id, step),
        )


def left_out_of(conn: psycopg.Connection[Any], run_id: int, step_id: str) -> list[Any] | None:
    row = conn.execute(
        "select left_out from app.run_steps where run_id = %s and step_id = %s", (run_id, step_id)
    ).fetchone()
    return row[0] if row else None


def set_left_out(
    conn: psycopg.Connection[Any], run_id: int, step_id: str, found: list[Any]
) -> None:
    conn.execute(
        "update app.run_steps set left_out = %s where run_id = %s and step_id = %s",
        (Jsonb(found), run_id, step_id),
    )
