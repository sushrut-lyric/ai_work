# What an ask begins with: its context, and the first message the model is given.
from typing import Any

from api import db, settings
from api.agent import prompt, result, store
from api.agent.context import Context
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
    schema = f"ask_{ask_id}"
    visible = schemas.make_scratch(schema, found, run_id)
    names = [t.table for t in found] + visible
    ctx = Context(note_id, ask_id, found, profiles, schema, names)
    body = prompt.context(ctx, current[1] if current else None, history)
    content = [{"type": "text", "text": body}, {"type": "text", "text": ask["text"]}]
    return ctx, [{"role": "user", "content": content}]
