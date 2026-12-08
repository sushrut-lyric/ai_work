# What an ask begins with: its context, and the first message the model is given.
from typing import Any

from api import db, settings
from api.agent import store
from api.agent.ask import prompt, result
from api.agent.tools.context import Context
from api.notes import store as notes
from api.notes.schema import Note
from api.notes.view import build_view
from api.runs import schemas
from api.runs import store as runs
from api.tables import intake
from api.tables import store as tables
from api.tables.schema import Table
from api.visuals import store as visual_forms

Messages = list[dict[str, Any]]


def begin(ask_id: int) -> tuple[Context, Messages]:
    with db.connection() as conn:
        ask = store.get(conn, ask_id)
        note_id = ask["note_id"]
        history = [
            h | {"did": result.one_line(h["reply"], h["result"])}
            for h in store.finished(conn, note_id, settings.HISTORY_ASKS)
        ]
        found = [intake.as_table(r) for r in tables.list_tables(conn, note_id)]
        profiles = tables.profiles(conn, note_id)
        current = notes.current(conn, note_id)
        run_id = runs.run_of_current(conn, note_id)
        ran_all = runs.state_of(conn, run_id) if run_id else {"steps": {}, "checks": {}}
        ran = ran_all["steps"]
        draft = notes.building(conn, note_id, "draft")
        plan = None if current else notes.building(conn, note_id, "plan")
        draft_run = runs.kept_run_of(conn, note_id, draft[0]) if draft else None
        draft_ran = runs.state_of(conn, draft_run) if draft_run else None
    schema = f"ask_{ask_id}"
    visible = schemas.make_scratch(schema, found, draft_run or run_id)
    names = [t.table for t in found] + visible
    ctx = Context(note_id, ask_id, found, profiles, schema, names)
    ctx.before = current[1] if current else plan[1] if plan else None
    ctx.asked = ask["text"]
    planning = plan is not None or (ask["plan_first"] and current is None)
    ctx.state = "draft" if draft else "built" if current else "plan" if planning else "none"
    rows = {sid: s["rows"] for sid, s in ran.items()}
    ended = {
        cid: {"state": c["state"], "rows": c["rows"], "error": c["error"]}
        for cid, c in ran_all["checks"].items()
    }
    body = prompt.context(ctx, ctx.before, history, rows, ended, ask["steps"])
    if draft and draft_ran:
        body = prompt.with_draft(body, draft[1], draft_ran)
    if ask["attached"]:
        # What the page shows: the draft if one waits, else the current version
        shown, shown_ran = (draft[1], draft_ran) if draft and draft_ran else (ctx.before, ran_all)
        groups = _groups(shown, shown_ran, found) if shown else []
        with db.connection() as conn:
            drawn = visual_forms.visuals_of(conn, note_id)
        body = prompt.with_attached(body, ask["attached"], shown, groups, drawn)
    content = [{"type": "text", "text": body}, {"type": "text", "text": ask["text"]}]
    return ctx, [{"role": "user", "content": content}]


def _groups(note: Note, ran: dict[str, Any], found: list[Table]) -> list[dict[str, Any]]:
    """The groups the page draws, with their tables by the name the context uses."""
    named = {t.id: t.table for t in found}
    return [
        g | {"inputs": [named.get(i, i) for i in g["inputs"]]}
        for g in build_view(note, ran, found)["groups"]
    ]
