# The compare_with_query tool: the builder's own SELECT against an output of the note just built.
import re
from typing import Any

import psycopg

from api import db
from api.agent.tools.context import Context
from api.compare import compare
from api.notes import store as notes
from api.runs import store as runs
from api.runs.validate import sql_problem

Reply = dict[str, Any]
NOT_PASTED = (
    "This SQL is not in the builder's message. Compare only the query they pasted, as written."
)
NOT_BUILT = "Nothing is built in this ask yet. Call save_note first, then compare."
NO_OUTPUT = "There is no output with that id in the note."


def squash(text: str) -> str:
    """Spaces, tabs and line breaks collapsed to one space, and a final semicolon dropped. Pure."""
    return re.sub(r"\s+", " ", text).strip().rstrip(";").strip()


def pasted(query: str, asked: str) -> bool:
    """The query is in the builder's message, character for character once spaces collapse."""
    return bool(squash(query)) and squash(query) in squash(asked)


def compare_with_query(ctx: Context, args: Reply) -> Reply:
    query = squash(str(args.get("sql", "")))
    if not pasted(query, ctx.asked):
        return {"error": NOT_PASTED}
    if not any(s["ok"] for s in ctx.saves):
        return {"error": NOT_BUILT}
    problem = sql_problem(query, set(ctx.visible))
    if problem:
        return {"error": problem}
    with db.connection() as conn:
        current = notes.current(conn, ctx.note_id)
        run_id = runs.run_of_current(conn, ctx.note_id)
        ran = runs.state_of(conn, run_id)["steps"] if run_id else {}
    output = (
        next((o for o in current[1].outputs if o.id == args.get("output")), None)
        if current
        else None
    )
    if output is None or output.step not in ran:
        return {"error": NO_OUTPUT}
    try:
        found = compare.against_query(ctx.schema, query, ran[output.step])
    except psycopg.Error as failure:  # the builder's query did not run: the database says why
        return {"error": failure.diag.message_primary or str(failure)}
    ctx.owns.append({"output": output.id, **found})
    return found
