# The tools offered to the model, and the one place a tool call is run.
from collections.abc import Callable
from typing import Any

from api.agent import prompt, queries, saving
from api.agent.context import Context
from api.notes.schema import note_json_schema

Reply = dict[str, Any]
HANDLERS: dict[str, Callable[[Context, Reply], Reply]] = {
    "list_tables": queries.list_tables,
    "describe_table": queries.describe_table,
    "run_query": queries.run_query,
    "save_note": saving.save_note,
}


def _object(**properties: str) -> Reply:
    return {
        "type": "object",
        "properties": {k: {"type": v} for k, v in properties.items()},
        "required": list(properties),
        "additionalProperties": False,
    }


def offered() -> list[Reply]:
    words = prompt.tool_descriptions()
    schemas = {
        "list_tables": _object(),
        "describe_table": _object(table="string"),
        "run_query": _object(sql="string"),
        "save_note": note_json_schema(),
    }
    tools: list[Reply] = [
        {"name": n, "description": words[n], "input_schema": schemas[n]} for n in HANDLERS
    ]
    tools[-1]["strict"] = True  # save_note: the input always fits the schema
    return tools


def call(ctx: Context, name: str, args: Reply) -> Reply:
    handler = HANDLERS.get(name)
    if handler is None:
        return {"error": f"There is no tool {name}."}
    return handler(ctx, args)
