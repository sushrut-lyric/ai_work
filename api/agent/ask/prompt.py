# What the model is sent: the router as the system prompt, and the context. No instruction text.
import json
from typing import Any

from api import settings
from api.agent.tools import skill_files
from api.agent.tools.context import Context
from api.notes.schema import Note


def system() -> str:
    return skill_files.text(skill_files.ROUTER)


def context(
    ctx: Context,
    note: Note | None,
    history: list[dict[str, Any]],
    rows: dict[str, int | None] | None = None,
    checks: dict[str, dict[str, Any]] | None = None,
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
        "state": "built" if note else "none",
        "tables": tables,
        "note": note.model_dump() if note else None,
        "rows_of_each_step": rows or {},
        "checks_of_each": checks or {},
        "earlier": earlier,
    }
    return json.dumps(body, default=str, separators=(",", ":"))
