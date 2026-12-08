# The save_note tool: check the note, make a version, run it, say what happened.
from typing import Any

from pydantic import ValidationError

from api import db
from api.agent.tools.context import Context
from api.notes import diff
from api.notes import store as notes
from api.notes.schema import Note
from api.runs import runner, schemas, validate
from api.runs import store as runs

Reply = dict[str, Any]


def save_note(ctx: Context, args: Reply) -> Reply:
    try:
        note = Note.model_validate(args)
    except ValidationError as failure:
        found = [
            {"where": ".".join(str(p) for p in e["loc"]) or "note", "problem": e["msg"]}
            for e in failure.errors()[:5]
        ]
        return record(ctx, not_saved(found), None)
    found = validate.problems(note, [t.table for t in ctx.tables])
    if found:
        return record(ctx, not_saved(found), None)
    if ctx.state == "plan":
        return keep_plan(ctx, note)
    with db.connection() as conn:
        previous = runs.run_of_current(conn, ctx.note_id)
        was = notes.current(conn, ctx.note_id)
        version = notes.create_version(conn, ctx.note_id, note, ctx.ask_id)
    result = runner.run_version(ctx.note_id, version, note, ctx.tables, previous)
    with db.connection() as conn:
        shown = runs.state_of(conn, result.run_id)
        if result.ok:
            notes.make_current(conn, ctx.note_id, version, undo_to=was[0] if was else None)
        else:
            notes.set_status(conn, ctx.note_id, version, "failed")
    if result.ok:
        schemas.prune(ctx.note_id)
        tables = [s.table for s in note.steps]
        schemas.expose(ctx.schema, result.run_id, tables)
        ctx.visible += [t for t in tables if t not in ctx.visible]
    reply = {
        "ok": result.ok,
        "version": version if result.ok else None,
        "problems": [],
        "steps": [step_line(s.id, shown["steps"][s.id]) for s in note.steps],
        "checks": [check_line(c.id, shown["checks"][c.id]) for c in note.checks],
    }
    return record(ctx, reply, note)


def keep_plan(ctx: Context, note: Note) -> Reply:
    """Plan first: the note is kept as the plan, replacing an older one, and nothing runs."""
    with db.connection() as conn:
        older = notes.building(conn, ctx.note_id, "plan")
        if older:
            notes.set_status(conn, ctx.note_id, older[0], "replaced")
        version = notes.create_version(conn, ctx.note_id, note, ctx.ask_id, "plan")
    reply = {
        "ok": True,
        "version": version,
        "plan": True,
        "problems": [],
        "steps": [
            {"id": s.id, "state": "planned", "rows": None, "error": None} for s in note.steps
        ],
        "checks": [
            {"id": c.id, "state": "planned", "rows": None, "error": None} for c in note.checks
        ],
    }
    return record(ctx, reply, note)


def not_saved(problems: list[dict[str, str]]) -> Reply:
    return {"ok": False, "version": None, "problems": problems, "steps": [], "checks": []}


def step_line(step_id: str, ran: Reply) -> Reply:
    state = "skipped" if ran["state"] in ("planned", "running") else ran["state"]
    return {"id": step_id, "state": state, "rows": ran["rows"], "error": ran["error"]}


def check_line(check_id: str, ran: Reply) -> Reply:
    return {"id": check_id, "state": ran["state"], "rows": ran["rows"], "error": ran["error"]}


def record(ctx: Context, reply: Reply, note: Note | None, draft: bool = False) -> Reply:
    """Keeps what was saved for the result block. The model is not shown the assumptions."""
    assumptions = [a.model_dump() for a in note.assumptions] if note and reply["ok"] else []
    outputs = len(note.outputs) if note else 0
    changed = diff.cards_changed(ctx.before, note) if note and reply["ok"] else None
    titles = [{"id": c.id, "title": c.title} for c in note.checks] if note else []
    ctx.saves.append(
        reply
        | {"assumptions": assumptions, "outputs": outputs, "diff": changed, "check_titles": titles}
        | {"draft": draft, "plan": reply.get("plan", False)}
    )
    return reply
