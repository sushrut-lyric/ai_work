# The change_note tool: apply what to put and delete, run it as a draft, say what moved.
from typing import Any

from pydantic import ValidationError

from api import db
from api.agent.tools.context import Context
from api.agent.tools.saving import check_line, not_saved, record, step_line
from api.changes import drafts, ops
from api.compare import store as compare_store
from api.notes.diff import marks
from api.notes.schema import Note
from api.runs import schemas, validate
from api.runs import store as runs

Reply = dict[str, Any]


def change_note(ctx: Context, args: Reply) -> Reply:
    change, problems = ops.parse(args)
    with db.connection() as conn:
        base = drafts.base(conn, ctx.note_id)
    if change is None or base is None:
        return record(ctx, not_saved(problems or [_no_note()]), None, True)
    changed, problems = ops.apply(base[1], change)
    try:
        note = Note.model_validate(changed.model_dump())
    except ValidationError as failure:
        problems += [{"where": "note", "problem": e["msg"]} for e in failure.errors()[:5]]
    problems += validate.problems(changed, [t.table for t in ctx.tables])
    if problems:
        return record(ctx, not_saved(problems), None, True)
    made = drafts.make(ctx.note_id, ctx.ask_id, note, ctx.tables)
    with db.connection() as conn:
        shown = runs.state_of(conn, made.run_id)
        compared = compare_store.compare_of(conn, made.run_id)
    if made.ok:
        tables = [s.table for s in note.steps]
        schemas.expose(ctx.schema, made.run_id, tables)  # run_query now reads the changed steps
        ctx.visible += [t for t in tables if t not in ctx.visible]
    reply = {
        "ok": made.ok,
        "version": made.version if made.ok else None,
        "draft": made.draft,
        "problems": [],
        "steps": [step_line(s.id, shown["steps"][s.id]) for s in note.steps],
        "checks": [check_line(c.id, shown["checks"][c.id]) for c in note.checks],
        "marks": _marks(ctx.before, note, shown) if made.ok else None,
        # Made by the database: each output against the current version, row by row
        "compared": (compared or {}).get("outputs"),
    }
    return record(ctx, reply, note, made.draft)


def _marks(before: Note | None, note: Note, shown: Reply) -> Reply:
    """Ids added, modified and deleted against the current version, and steps that ran again."""
    found = marks(before, note) if before else {}
    by = {m: [k for k, v in found.items() if v == m] for m in ("added", "modified", "deleted")}
    affected = [
        s.id for s in note.steps if s.id not in found and shown["steps"][s.id]["state"] == "ran"
    ]
    return by | {"affected": affected}


def _no_note() -> dict[str, str]:
    return {"where": "note", "problem": "There is no note to change. Build one first."}
