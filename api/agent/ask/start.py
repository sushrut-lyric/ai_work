# What an ask begins with: its context, and the first message the model is given.
from typing import Any

from api import db, settings
from api.agent import store
from api.agent.ask import prompt, result
from api.agent.tools.context import Context
from api.notes import store as notes
from api.runs import schemas
from api.runs import store as runs
from api.tables import intake
from api.tables import store as tables

Messages = list[dict[str, Any]]


def begin(ask_id: int) -> tuple[Context, Messages]:
    with db.connection() as conn:
        ask = store.get(conn, ask_id)
        note_id = ask["note_id"]
        history = [
            h | {"did": result.one_line(h["reply"], h["result"])}
            for h in store.finished(conn, note_id, settings.HISTORY_ASKS)
        ]
        found = [intake.as_table(r) for r in tables.list_tables(conn)]
        profiles = tables.profiles(conn)
        current = notes.current(conn, note_id)
        run_id = runs.run_of_current(conn, note_id)
        ran_all = runs.state_of(conn, run_id) if run_id else {"steps": {}, "checks": {}}
        ran = ran_all["steps"]
        draft = notes.building(conn, note_id, "draft")
        draft_run = runs.kept_run_of(conn, note_id, draft[0]) if draft else None
        draft_ran = runs.state_of(conn, draft_run) if draft_run else None
    schema = f"ask_{ask_id}"
    visible = schemas.make_scratch(schema, found, draft_run or run_id)
    names = [t.table for t in found] + visible
    ctx = Context(note_id, ask_id, found, profiles, schema, names)
    ctx.before = current[1] if current else None
    ctx.state = "draft" if draft else "built" if current else "none"
    rows = {sid: s["rows"] for sid, s in ran.items()}
    ended = {
        cid: {"state": c["state"], "rows": c["rows"], "error": c["error"]}
        for cid, c in ran_all["checks"].items()
    }
    body = prompt.context(ctx, ctx.before, history, rows, ended)
    if draft and draft_ran:
        body = prompt.with_draft(body, draft[1], draft_ran)
    if ask["attached"]:
        body = prompt.with_attached(body, ask["attached"], draft[1] if draft else ctx.before)
    content = [{"type": "text", "text": body}, {"type": "text", "text": ask["text"]}]
    return ctx, [{"role": "user", "content": content}]
