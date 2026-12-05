# The tools offered to the model, and the one place a tool call is run.
from collections.abc import Callable
from typing import Any

from api.agent.tools import changing, queries, saving, skill_files
from api.agent.tools.context import Context
from api.changes.ops import Change
from api.notes.schema import note_json_schema, strict_schema

Reply = dict[str, Any]
STRICT = ("save_note", "change_note", "read_skill")
HANDLERS: dict[str, Callable[[Context, Reply], Reply]] = {
    "read_skill": skill_files.read,
    "list_tables": queries.list_tables,
    "describe_table": queries.describe_table,
    "run_query": queries.run_query,
    "save_note": saving.save_note,
    "change_note": changing.change_note,
}
READING = ("read_skill", "list_tables", "describe_table", "run_query")
BY_STATE = {  # POC-PLAN.md 5.7: which tools the state of the note offers
    "none": (*READING, "save_note"),
    "plan": (*READING, "save_note"),  # save_note keeps a plan and runs nothing
    "built": (*READING, "change_note"),
    "draft": (*READING, "change_note"),
}


def _object(**properties: str) -> Reply:
    return {
        "type": "object",
        "properties": {k: {"type": v} for k, v in properties.items()},
        "required": list(properties),
        "additionalProperties": False,
    }


def _read_skill_schema() -> Reply:
    """A path that is not a file of the skill cannot be asked for."""
    return {
        "type": "object",
        "properties": {"path": {"type": "string", "enum": skill_files.paths()}},
        "required": ["path"],
        "additionalProperties": False,
    }


def offered(state: str = "none") -> list[Reply]:
    """The tools for the state of the note: none, plan, built or draft."""
    words = skill_files.tool_descriptions()
    schemas = {
        "read_skill": _read_skill_schema(),
        "list_tables": _object(),
        "describe_table": _object(table="string"),
        "run_query": _object(sql="string"),
        "save_note": note_json_schema(),
        "change_note": strict_schema(Change),
    }
    tools: list[Reply] = [
        {"name": n, "description": words[n], "input_schema": schemas[n]} for n in BY_STATE[state]
    ]
    for tool in tools:
        if tool["name"] in STRICT:
            tool["strict"] = True  # the input always fits the schema
    return tools


def call(ctx: Context, name: str, args: Reply) -> Reply:
    handler = HANDLERS.get(name) if name in BY_STATE[ctx.state] else None
    if handler is None:
        return {"error": f"There is no tool {name} for a note in the state {ctx.state}."}
    return handler(ctx, args)
