# The skill folder as the agent meets it: SKILL.md, the files it opens, its version, its tool words.
import re
from typing import Any

from api import settings
from api.agent.tools.context import Context

ROUTER = "SKILL.md"
TOOLS_FILE = (
    "references/mechanics/mechanics_tools.md"  # its `## name` blocks are the tool descriptions
)


def text(path: str) -> str:
    return (settings.SKILL_DIR / path).read_text().strip()


def version() -> str:
    found = re.search(r"^version:\s*(\S+)", text(ROUTER), re.MULTILINE)
    assert found is not None
    return found.group(1)


def paths() -> list[str]:
    """Every file the agent may open, as a path under references/."""
    root = settings.SKILL_DIR / "references"
    found = (str(p.relative_to(root)) for p in root.rglob("*.md"))
    return sorted(p for p in found if f"references/{p}" != TOOLS_FILE)


def read(_ctx: Context, args: dict[str, Any]) -> dict[str, Any]:
    path = str(args.get("path", ""))
    if path not in paths():
        return {"error": f"There is no file {path}. The files are: {', '.join(paths())}."}
    return {"path": path, "text": text(f"references/{path}")}


def tool_descriptions() -> dict[str, str]:
    """`## name` and the text under it, for each tool, from the tools file of the skill."""
    parts = re.split(r"^## (\w+)\n", text(TOOLS_FILE) + "\n", flags=re.MULTILINE)
    return {name: body.strip() for name, body in zip(parts[1::2], parts[2::2], strict=True)}
