# Picks the skill files that are sent and shapes what the model is given. No instruction text here.
import json
import re
from pathlib import Path
from typing import Any

from api import settings
from api.agent.context import Context
from api.notes.schema import Note

SKILL = Path(__file__).parent / "skill"
FILES = ["SKILL.md", "workflows/build.md", "references/sql.md", "references/plain_lines.md"]


def skill_version() -> str:
    found = re.search(r"^version:\s*(\S+)", (SKILL / "SKILL.md").read_text(), re.MULTILINE)
    assert found is not None
    return found.group(1)


def system() -> str:
    return "\n\n---\n\n".join((SKILL / name).read_text().strip() for name in FILES)


def tool_descriptions() -> dict[str, str]:
    """`## name` and the text under it, for each tool, from skill/tools.md."""
    parts = re.split(r"^## (\w+)\n", (SKILL / "tools.md").read_text(), flags=re.MULTILINE)
    return {name: text.strip() for name, text in zip(parts[1::2], parts[2::2], strict=True)}


def context(ctx: Context, note: Note | None, history: list[dict[str, Any]]) -> str:
    """The tables with their profiles, the current note and the last asks, as one JSON text."""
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
    body = {"tables": tables, "note": note.model_dump() if note else None, "earlier": earlier}
    return json.dumps(body, default=str, separators=(",", ":"))
