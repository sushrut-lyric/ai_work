# Writes the log of one ask as a plain HTML page: each model turn and tool call, time and tokens.
import html
import json
from datetime import datetime
from typing import Any

RESULT_CHARS = 4_000  # a tool result longer than this is cut on the page. The ask keeps all of it

STYLE = (
    "body{font:14px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;"
    "padding:0 1rem;color:#222}"
    "h1{font-size:1.25rem}h2{font-size:1rem;margin:1.5rem 0 .25rem}"
    "pre{background:#f4f4f4;padding:.6rem;overflow-x:auto;white-space:pre-wrap;margin:.25rem 0}"
    ".meta{color:#666}.failed{color:#b00020}"
)


def render(ask: dict[str, Any]) -> str:
    """The whole page for one row of app.asks. Pure: no database, no clock."""
    events = ask["events"]
    body = [
        f"<h1>Ask {ask['id']}: {_e(ask['status'])}</h1>",
        f"<p class='meta'>{_meta(ask)}</p>",
        f"<h2>Asked</h2><pre>{_e(ask['text'])}</pre>",
        *[_event(n, e) for n, e in enumerate(events, start=1)],
        f"<h2>Reply</h2><pre>{_e(ask['reply'] or '(none)')}</pre>",
        f"<h2>Result</h2><pre>{_e(_json(ask['result']))}</pre>",
    ]
    return (
        f"<!doctype html><meta charset='utf-8'><title>Ask {ask['id']}</title>"
        f"<style>{STYLE}</style>{''.join(body)}"
    )


def _meta(ask: dict[str, Any]) -> str:
    seconds = _seconds(ask["started_at"], ask["finished_at"])
    parts = [
        f"note {_e(ask['note_id'])}",
        f"model {_e(ask['model'] or 'none, a press of Run')}",
        f"skill {_e(ask['skill_version'])}",
        f"tokens in {ask['tokens_in']:,}, out {ask['tokens_out']:,}",
        f"{seconds:.1f} s" if seconds is not None else "still running",
    ]
    return " · ".join(parts)


def _seconds(started: datetime, finished: datetime | None) -> float | None:
    return None if finished is None else (finished - started).total_seconds()


def _event(n: int, event: dict[str, Any]) -> str:
    if event["kind"] == "model":
        usage = event["usage"]
        head = f"{n}. Model, {event['ms']} ms, stop {_e(event['stop'])}, {_tokens(usage)}"
        return f"<h2>{head}</h2>{''.join(_block(b) for b in event['blocks'])}"
    result = _json(event["result"])
    cut = result[:RESULT_CHARS] + ("\n... cut on this page" if len(result) > RESULT_CHARS else "")
    failed = " class='failed'" if _failed(event["result"]) else ""
    head = f"{n}. Tool {_e(event['name'])}, {event['ms']} ms"
    return f"<h2{failed}>{head}</h2><pre>{_e(_json(event['input']))}</pre><pre>{_e(cut)}</pre>"


def _block(block: dict[str, Any]) -> str:
    if block["type"] == "text":
        return f"<pre>{_e(block['text'])}</pre>"
    if block["type"] == "tool_use":
        return f"<pre>asks for {_e(block['name'])}</pre>"
    return ""


def _tokens(usage: dict[str, Any]) -> str:
    return f"{usage.get('input_tokens', 0):,} in, {usage.get('output_tokens', 0):,} out"


def _failed(result: Any) -> bool:
    return isinstance(result, dict) and bool(result.get("error") or result.get("ok") is False)


def _json(value: Any) -> str:
    return json.dumps(value, indent=2, default=str, ensure_ascii=False)


def _e(value: object) -> str:
    return html.escape(str(value))
