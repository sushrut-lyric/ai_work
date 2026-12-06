# One ask, start to end: the hand-written loop on the Messages API, with its caps and its log.
import json
import time
from typing import Any

import anthropic

from api import db, settings
from api.agent import store
from api.agent.ask import prompt, result, start
from api.agent.ask.replay import client
from api.agent.tools import registry
from api.agent.tools.context import Context
from api.runs import schemas

Messages = list[dict[str, Any]]


def answer(ask_id: int) -> None:
    """Runs one ask. Whatever happens it ends done or failed, and its scratch schema is gone."""
    ctx = None
    try:
        ctx, messages = start.begin(ask_id)
        stopped = _converse(ctx, messages)
        _end(ctx, stopped)
    except Exception as failure:  # recorded on the ask and the version, then raised to the log
        _fail(ask_id, failure)
        raise
    finally:
        if ctx:
            schemas.drop([ctx.schema])


def _converse(ctx: Context, messages: Messages) -> str | None:
    """The rounds. Returns why the ask stopped early, or None when the model answered in text."""
    worked = opened = 0
    while worked < settings.TOOL_ROUNDS:
        left = settings.ASK_SECONDS - (time.monotonic() - ctx.started)
        if left <= 0 or ctx.tokens_in + ctx.tokens_out > settings.ASK_TOKEN_CEILING:
            return f"The ask used up its {settings.ASK_SECONDS} seconds or its tokens. Try again."
        try:
            asked = time.monotonic()
            reply = _call(messages, min(left, settings.ASK_CALL_TIMEOUT_S), ctx.state)
        except anthropic.APIError as failure:
            return f"The model did not answer: {type(failure).__name__}. Try again."
        _take_note_of(ctx, reply, int((time.monotonic() - asked) * 1000))
        if reply.stop_reason == "max_tokens":
            return "The model ran out of room before it finished the note. Try again."
        if reply.stop_reason != "tool_use":
            return None
        messages += [{"role": "assistant", "content": reply.content}, _run_tools(ctx, reply)]
        if all(b.name == "read_skill" for b in reply.content if b.type == "tool_use"):
            opened += 1
            if opened > settings.SKILL_READS:
                return "The agent kept opening files of its instructions without starting."
            continue
        worked += 1
        if sum(1 for s in ctx.saves if not s["ok"]) > settings.REPAIRS:
            return f"The note still did not run after {settings.REPAIRS} repairs."
    return f"The agent used all {settings.TOOL_ROUNDS} rounds without finishing."


def _call(messages: Messages, timeout: float, state: str) -> Any:
    arguments: dict[str, Any] = {
        "model": settings.MODEL,
        "max_tokens": settings.ASK_MAX_TOKENS,
        "system": prompt.system(),
        "tools": registry.offered(state),
        "messages": messages,
        "timeout": timeout,
    }
    return client().messages.create(**arguments)


def _take_note_of(ctx: Context, reply: Any, ms: int) -> None:
    ctx.tokens_in += reply.usage.input_tokens
    ctx.tokens_out += reply.usage.output_tokens
    ctx.text = "\n".join(b.text for b in reply.content if b.type == "text").strip() or ctx.text
    blocks = [b.model_dump(mode="json") for b in reply.content]
    usage = reply.usage.model_dump(mode="json")
    stop = reply.stop_reason
    _log(ctx, {"kind": "model", "blocks": blocks, "usage": usage, "stop": stop, "ms": ms})


def _run_tools(ctx: Context, reply: Any) -> dict[str, Any]:
    results = []
    for block in (b for b in reply.content if b.type == "tool_use"):
        started = time.monotonic()
        outcome = registry.call(ctx, block.name, dict(block.input))
        ms = int((time.monotonic() - started) * 1000)
        event = {"kind": "tool", "name": block.name, "input": block.input, "result": outcome}
        _log(ctx, event | {"ms": ms})
        body = json.dumps(outcome, default=str)
        results.append({"type": "tool_result", "tool_use_id": block.id, "content": body})
    return {"role": "user", "content": results}


def _log(ctx: Context, event: dict[str, Any]) -> None:
    with db.connection() as conn:
        store.add_event(conn, ctx.ask_id, event)


def _end(ctx: Context, stopped: str | None) -> None:
    block = result.result_of(ctx.saves, stopped, ctx.owns, ctx.visuals)
    status = "failed" if stopped and not block["changed"] else "done"
    with db.connection() as conn:
        store.finish(conn, ctx.ask_id, status, ctx.text, block, (ctx.tokens_in, ctx.tokens_out))


def _fail(ask_id: int, failure: Exception) -> None:
    block = {"changed": False, "reason": f"The agent stopped: {failure}"}
    with db.connection() as conn:
        store.finish(conn, ask_id, "failed", "", block, (0, 0))
    schemas.recover()
