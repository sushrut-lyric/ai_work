# Run: the current version again on the tables as they are now, then what moved since the last run.
from typing import Any

from api import db
from api.agent import store as asks
from api.compare import compare
from api.compare import store as compare_store
from api.compare.moved import moved
from api.errors import AppError
from api.notes.view import build_view
from api.runs import runner, schemas, shown
from api.runs import store as runs
from api.tables import intake
from api.tables import store as tables_store

NOTHING_BUILT = "There is nothing built to run yet. Say what you need first."
DRAFT_WAITS = "A draft waits. Accept or reject it first, then run."
RUN_TEXT = "Run"  # how the builder's press of Run shows in the chat
WITH = "the last run"


def run_now(note_id: str) -> dict[str, Any]:
    """Runs the current version, copying every step whose SQL and inputs did not change.

    The press is kept as a row of the chat, with no model, so the busy rule and the reload hold.
    """
    with db.connection() as conn:
        found = shown.load(conn, note_id)
        current = shown.pick(found)
        if current is None or current.status != "current" or current.run_id is None:
            raise AppError("not_found", NOTHING_BUILT)
        if shown.pick_draft(found) or shown.drafting_run(found):
            raise AppError("busy", DRAFT_WAITS)
        on_hand = [intake.as_table(r) for r in tables_store.list_tables(conn, note_id)]
        ask_id = asks.create(conn, note_id, RUN_TEXT, [], None, None)  # refused while one works
    try:
        result = _run(note_id, current, on_hand, ask_id)
    except Exception:
        with db.connection() as conn:
            asks.finish(conn, ask_id, "failed", "", {"kind": "ran", "ok": False}, (0, 0))
        raise
    with db.connection() as conn:
        status = "done" if result["ok"] else "failed"
        asks.finish(conn, ask_id, status, "", result, (0, 0))
    schemas.prune(note_id)
    return result


def _run(note_id: str, current: shown.Shown, on_hand: list[Any], ask_id: int) -> dict[str, Any]:
    before = current.run_id
    assert before is not None
    ran = runner.run_version(note_id, current.version, current.note, on_hand, before)
    if not ran.ok:
        return {"kind": "ran", "ok": False, "reason": ran.error}
    with db.connection() as conn:
        asks.add_event(conn, ask_id, {"kind": "compare"})  # what the page says meanwhile
        states = runs.states_of(conn, [before, ran.run_id])
    found = compare.compare_runs(
        compare.Side(before, current.note, states[before]),
        compare.Side(ran.run_id, current.note, states[ran.run_id]),
        WITH,
    )
    with db.connection() as conn:
        compare_store.set_compare(conn, ran.run_id, found)
    view = build_view(
        current.note,
        states[ran.run_id],
        on_hand,
        base=(current.note, states[before]),
        compared=found,
    )
    done = [s["state"] for s in states[ran.run_id]["steps"].values()]
    return {
        "kind": "ran",
        "ok": True,
        "ran": done.count("ran"),
        "reused": done.count("reused"),
        "moved": moved(view),
    }
