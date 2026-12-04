# What /api/health reports: the database, the sql_runner role, and one call to the model.
import time
import uuid
from typing import Any

import anthropic
import psycopg
from psycopg import sql
from psycopg_pool import PoolTimeout

from api import db, settings
from api.agent.ask.replay import client

_deep_cache: dict[str, Any] = {"at": None, "result": None}


def db_status() -> str:
    try:
        with db.connection() as conn:
            conn.execute("select 1")
    except (psycopg.Error, PoolTimeout) as error:
        return f"error: {error}"
    return "ok"


def runner_status() -> str:
    """Makes a scratch schema, then proves sql_runner works in it and cannot see app or raw."""
    schema = f"health_{uuid.uuid4().hex[:12]}"
    try:
        _make_scratch(schema)
        with db.as_runner(schema) as conn:
            conn.execute("create table probe as select 1 as n")
            if conn.execute("select n from probe").fetchone() != (1,):
                return "error: sql_runner read back the wrong value"
        for hidden in ("app", "raw"):
            if not _is_refused(schema, hidden):
                return f"error: sql_runner can reach the {hidden} schema"
    except psycopg.Error as error:
        return f"error: {error}"
    finally:
        _drop_scratch(schema)
    return "ok"


def llm_status(model_client: anthropic.Anthropic) -> str:
    try:
        model_client.messages.create(
            model=settings.MODEL,
            max_tokens=settings.HEALTH_LLM_MAX_TOKENS,
            messages=[{"role": "user", "content": "Reply with the word ok."}],
        )
    except anthropic.APIError as error:
        return f"error: {error}"
    return "ok"


def check(now: float | None = None) -> dict[str, Any]:
    """The whole report. `ok` is true only when every part is ok (or replayed)."""
    now = time.monotonic() if now is None else now
    parts: dict[str, str] = {"db": db_status()}
    if parts["db"] == "ok":
        parts.update(_deep(now))
    good = ("ok", "replay")
    ok = len(parts) == 3 and all(value in good for value in parts.values())
    return {"ok": ok, "model": settings.MODEL, **parts}


def _deep(now: float) -> dict[str, str]:
    # The role proof makes a schema and the model call costs money, so a good answer is kept.
    at = _deep_cache["at"]
    if at is not None and now - at < settings.HEALTH_DEEP_CACHE_S:
        result: dict[str, str] = _deep_cache["result"]
        return result
    if settings.LLM_MODE == "replay":
        llm = "replay"
    elif not settings.ANTHROPIC_API_KEY:
        llm = "error: ANTHROPIC_API_KEY is not set"
    else:
        llm = llm_status(client())
    result = {"sql_runner": runner_status(), "llm": llm}
    if all(value in ("ok", "replay") for value in result.values()):
        _deep_cache.update(at=now, result=result)
    return result


def _make_scratch(schema: str) -> None:
    name = sql.Identifier(schema)
    runner = sql.Identifier(settings.RUNNER_ROLE)
    with db.connection() as conn:
        conn.execute(sql.SQL("create schema {}").format(name))
        conn.execute(sql.SQL("grant usage, create on schema {} to {}").format(name, runner))


def _drop_scratch(schema: str) -> None:
    with db.connection() as conn:
        conn.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(schema)))


def _is_refused(schema: str, hidden: str) -> bool:
    """True when sql_runner is refused entry to the schema `hidden`."""
    try:
        with db.as_runner(schema) as conn:
            conn.execute(sql.SQL("select 1 from {}.probe").format(sql.Identifier(hidden)))
    except psycopg.errors.InsufficientPrivilege:
        return True
    return False
