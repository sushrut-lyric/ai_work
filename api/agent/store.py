# Every SQL statement on app.asks.
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from api.errors import AppError

INTERRUPTED = {"changed": False, "reason": "The service restarted while this was building."}


def create(
    conn: psycopg.Connection[Any],
    note_id: str,
    text: str,
    attached: list[Any],
    model: str | None,  # None for a press of Run: no model is called
    skill_version: str | None,
    plan_first: bool = False,
    steps: str = "clear",
) -> int:
    try:
        with conn.transaction():
            row = conn.execute(
                "insert into app.asks "
                "(note_id, text, attached, model, skill_version, plan_first, steps) "
                "values (%s, %s, %s, %s, %s, %s, %s) returning id",
                (note_id, text, Jsonb(attached), model, skill_version, plan_first, steps),
            ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise AppError(
            "busy", "The agent is still working on your last ask. Wait for it."
        ) from None
    assert row is not None
    return int(row[0])


def get(conn: psycopg.Connection[Any], ask_id: int) -> dict[str, Any]:
    row = conn.execute(
        "select id, note_id, text, attached, status, events, plan_first, steps from app.asks "
        "where id = %s",
        (ask_id,),
    ).fetchone()
    assert row is not None
    keys = ("id", "note_id", "text", "attached", "status", "events", "plan_first", "steps")
    return dict(zip(keys, row, strict=True))


def record(conn: psycopg.Connection[Any], ask_id: int) -> dict[str, Any] | None:
    """Everything kept about one ask, for its log page. None when there is no such ask."""
    keys = (
        "id note_id text status reply result events model skill_version "
        "tokens_in tokens_out started_at finished_at"
    ).split()
    row = conn.execute(
        f"select {', '.join(keys)} from app.asks where id = %s", (ask_id,)
    ).fetchone()
    return dict(zip(keys, row, strict=True)) if row else None


def running(conn: psycopg.Connection[Any], note_id: str) -> dict[str, Any] | None:
    row = conn.execute(
        "select id, text, events from app.asks where note_id = %s and status = 'running'",
        (note_id,),
    ).fetchone()
    return dict(zip(("id", "text", "events"), row, strict=True)) if row else None


def add_event(conn: psycopg.Connection[Any], ask_id: int, event: dict[str, Any]) -> None:
    conn.execute(
        "update app.asks set events = events || %s where id = %s", (Jsonb([event]), ask_id)
    )


def finish(
    conn: psycopg.Connection[Any],
    ask_id: int,
    status: str,
    reply: str,
    result: dict[str, Any],
    tokens: tuple[int, int],
) -> None:
    conn.execute(
        "update app.asks set status = %s, reply = %s, result = %s, tokens_in = %s, "
        "tokens_out = %s, finished_at = now() where id = %s",
        (status, reply, Jsonb(result), tokens[0], tokens[1], ask_id),
    )


def finished(conn: psycopg.Connection[Any], note_id: str, limit: int) -> list[dict[str, Any]]:
    """The last asks that finished, oldest first."""
    rows = conn.execute(
        "select text, reply, result from (select id, text, reply, result from app.asks "
        "where note_id = %s and status <> 'running' order by id desc limit %s) q order by id",
        (note_id, limit),
    ).fetchall()
    return [dict(zip(("text", "reply", "result"), r, strict=True)) for r in rows]


def chat(conn: psycopg.Connection[Any], note_id: str) -> list[dict[str, Any]]:
    """Each ask, and for one that made a draft, what became of it: the status of its version.

    The events of an ask still running come too, so the page's state needs no second query.
    """
    rows = conn.execute(
        "select a.id, a.text, a.attached, a.status, a.reply, a.result, "
        "case when (a.result ->> 'draft')::boolean then v.status end, "
        "case when a.status = 'running' then a.events end, a.steps "
        "from app.asks a left join app.versions v "
        "on v.note_id = a.note_id and v.n = (a.result ->> 'version')::int "
        "where a.note_id = %s order by a.id",
        (note_id,),
    ).fetchall()
    keys = ("id", "text", "attached", "status", "reply", "result", "draft", "events", "steps")
    return [dict(zip(keys, r, strict=True)) for r in rows]


def fail_running(conn: psycopg.Connection[Any]) -> None:
    """At startup: an ask still running did not finish."""
    conn.execute(
        "update app.asks set status = 'failed', result = %s, finished_at = now() "
        "where status = 'running'",
        (Jsonb(INTERRUPTED),),
    )


def delete_of(conn: psycopg.Connection[Any], note_id: str) -> None:
    """The chat of a note being deleted."""
    conn.execute("delete from app.asks where note_id = %s", (note_id,))
