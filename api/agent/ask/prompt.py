# What the model is sent: the router as the system prompt, and the context. No instruction text.
import json
from typing import Any

from api import settings
from api.agent.tools import skill_files
from api.agent.tools.context import Context
from api.notes.schema import Note, step_sql


def system() -> str:
    return skill_files.text(skill_files.ROUTER)


def context(
    ctx: Context,
    note: Note | None,
    history: list[dict[str, Any]],
    rows: dict[str, int | None] | None = None,
    checks: dict[str, dict[str, Any]] | None = None,
    steps: str = "clear",
) -> str:
    """The state, the tables with their profiles, the note with its rows, and the last asks."""
    tables = [
        {
            "table": t.table,
            "name": t.name,
            "rows": t.rows,
            "columns": ctx.profiles.get(t.table, [])[: settings.PROFILE_COLUMNS]
            or [{"name": c.name, "type": c.type} for c in t.columns[: settings.PROFILE_COLUMNS]],
            "more_columns": max(0, len(t.columns) - settings.PROFILE_COLUMNS),
        }
        for t in ctx.tables
    ]
    earlier = [{"asked": h["text"], "said": h["reply"], "did": h["did"]} for h in history]
    body = {
        "state": ctx.state,  # none, plan, built or draft
        "steps": steps,  # fewest or clear: the builder's choice in the ask box (G8)
        "tables": tables,
        "note": note.model_dump() if note else None,
        "rows_of_each_step": rows or {},
        "checks_of_each": checks or {},
        "earlier": earlier,
    }
    return json.dumps(body, default=str, separators=(",", ":"))


def with_draft(body: str, draft: Note, ran: dict[str, Any]) -> str:
    """The draft that waits, with its rows: a change ask revises it."""
    found = json.loads(body)
    found["draft"] = draft.model_dump()
    found["rows_of_each_draft_step"] = {sid: s["rows"] for sid, s in ran["steps"].items()}
    found["checks_of_each_draft"] = {
        cid: {"state": c["state"], "rows": c["rows"]} for cid, c in ran["checks"].items()
    }
    return json.dumps(found, default=str, separators=(",", ":"))


def with_attached(
    body: str,
    items: list[dict[str, Any]],
    note: Note | None,
    groups: list[dict[str, Any]] | None = None,
    visuals: list[dict[str, Any]] | None = None,
) -> str:
    """What the builder pointed at with @, as id and SQL, so the agent knows which is meant.

    A group is given as the steps, outputs and tables the page draws in it (the view's groups).
    """
    found = json.loads(body)
    found["attached"] = [
        _group(i, note, groups or [])
        if i.get("type") == "group"
        else _visual(i, visuals or [])
        if i.get("type") == "visual"
        else _resolve(i, note)
        for i in items
        if isinstance(i, dict)
    ]
    return json.dumps(found, default=str, separators=(",", ":"))


def _resolve(item: dict[str, Any], note: Note | None) -> dict[str, Any]:
    kind, card = item.get("type"), item.get("id")
    said: dict[str, Any] = {"type": kind, "id": card}
    if note is None:
        return said
    step = next((s for s in note.steps if s.id == card), None)
    check = next((c for c in note.checks if c.id == card), None)
    output = next((o for o in note.outputs if o.id == card), None)
    if kind == "line" and step:
        n = int(str(item.get("key", "")).rsplit(":", 1)[-1] or 0)
        lined = [p for p in step.parts if p.line]
        part = lined[n - 1] if 0 < n <= len(lined) else None
        return said | {
            "step": step.title,
            "line": part.line if part else None,
            "sql": part.sql if part else None,
        }
    if step:
        return said | {"title": step.title, "table": step.table, "sql": step_sql(step)}
    if check:
        return said | {"title": check.title, "sql": check.sql}
    if output:
        return said | {"name": output.name, "step": output.step}
    return said


def _group(item: dict[str, Any], note: Note | None, groups: list[dict[str, Any]]) -> dict[str, Any]:
    said: dict[str, Any] = {"type": "group", "id": item.get("id")}
    group = next((g for g in groups if g["id"] == item.get("id")), None)
    if note is None or group is None:
        return said | {"name": item.get("label")}
    steps = {s.id: s.title for s in note.steps}
    outputs = {o.id: o.name for o in note.outputs}
    return said | {
        "name": group["name"],
        "steps": [{"id": i, "title": steps.get(i)} for i in group["steps"]],
        "outputs": [{"id": i, "name": outputs.get(i)} for i in group["outputs"]],
        "tables": group["inputs"],
    }


def _visual(item: dict[str, Any], visuals: list[dict[str, Any]]) -> dict[str, Any]:
    """A visual as its form, the small form the server drew it from (G11)."""
    said: dict[str, Any] = {"type": "visual", "id": item.get("id")}
    found = next((v for v in visuals if v.get("id") == item.get("id")), None)
    if found is None:
        return said | {"title": item.get("label")}
    form = {
        k: found.get(k) for k in ("on", "kind", "agg", "measure", "by", "across") if found.get(k)
    }
    return said | {"title": found.get("title"), "form": form}
