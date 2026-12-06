# The tools offered to the model, and the one place a tool call is run.
from collections.abc import Callable
from typing import Any

from api.agent.tools import changing, own_query, queries, saving, skill_files, visualising
from api.agent.tools.context import Context
from api.changes.ops import Change
from api.notes.schema import note_json_schema, strict_schema

Reply = dict[str, Any]
STRICT = ("save_note", "change_note", "read_skill", "save_visuals")
HANDLERS: dict[str, Callable[[Context, Reply], Reply]] = {
    "read_skill": skill_files.read,
    "list_tables": queries.list_tables,
    "describe_table": queries.describe_table,
    "run_query": queries.run_query,
    "save_note": saving.save_note,
    "change_note": changing.change_note,
    "compare_with_query": own_query.compare_with_query,
    "save_visuals": visualising.save_visuals,
}
READING = ("read_skill", "list_tables", "describe_table", "run_query")
BY_STATE = {  # POC-PLAN.md 5.7: which tools the state of the note offers
    "none": (*READING, "save_note", "compare_with_query"),  # a pasted query, proven
    "plan": (*READING, "save_note"),  # save_note keeps a plan and runs nothing
    "built": (*READING, "change_note", "save_visuals"),
    "draft": (*READING, "change_note", "save_visuals"),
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


def _visuals_schema() -> Reply:
    """poc-contract agent_tools save_visuals: strict, so a kind or an aggregate is never made up."""
    text = {"type": "string"}
    item = {
        "type": "object",
        "additionalProperties": False,
        "required": ["on", "title", "kind", "agg", "measure", "by", "across"],
        "properties": {
            "on": text,
            "title": text,
            "kind": {"type": "string", "enum": ["kpi", "bar", "pivot"]},
            "agg": {"type": "string", "enum": ["count", "sum", "avg", "min", "max"]},
            "measure": text,
            "by": text,
            "across": text,
        },
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["visuals"],
        "properties": {"visuals": {"type": "array", "items": item}},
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
        "compare_with_query": _object(sql="string", output="string"),
        "save_visuals": _visuals_schema(),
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
