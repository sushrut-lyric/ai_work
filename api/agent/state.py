# The whole state of one note, as GET /api/notes/{id} sends it (POC-PLAN 5.8).
from typing import Any

import psycopg

from api.agent import store
from api.notes.view import build_view
from api.runs import shown as shown_runs
from api.runs import store as runs
from api.runs import validate
from api.tables import intake
from api.tables import store as tables_store


def note_state(conn: psycopg.Connection[Any], note_id: str) -> dict[str, Any]:
    """Six queries, whatever the state: the database can be far away, so each trip counts."""
    tables = [intake.as_table(r) for r in tables_store.list_tables(conn)]
    chat = store.chat(conn, note_id)
    ask = next(({**c} for c in chat if c["status"] == "running"), None)
    for c in chat:
        del c["events"]
    found = shown_runs.load(conn, note_id)
    shown = shown_runs.pick(found)
    building = shown is not None and shown.status == "building"
    waiting = shown_runs.pick_draft(found) if shown and not building else None
    drafting = shown_runs.drafting_run(found)
    run_id = shown.run_id if shown else None
    draft_run = waiting.run_id if waiting else None
    ids = [i for i in (run_id, draft_run, drafting) if i is not None]
    states = runs.states_of(conn, ids) if ids else {}
    run = states.get(run_id, {}) if run_id else {}
    if shown and shown.status == "plan":
        run = validate.planned(shown.note, [t.table for t in tables])
    draft = None
    if shown and waiting and draft_run is not None:
        base = (shown.note, run)
        draft = build_view(waiting.note, states[draft_run], tables, "draft", base)
    busy_run = states.get(drafting, {}) if drafting else run if building else {}
    return {
        "note": build_view(shown.note, run, tables, shown.status) if shown else None,
        "draft": draft,
        "version": shown.version if shown else None,
        "can_undo": draft is None and shown_runs.pick_previous(found) is not None,
        "stale": _stale(shown_runs.inputs_of(found, run_id), tables) if not building else False,
        "busy": _busy(ask, busy_run) if ask else None,
        "chat": chat,
    }


def _busy(ask: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    line = status_line(ask["events"], run.get("steps", {}))
    return {"ask_id": ask["id"], "text": ask["text"], "status": line}


def _stale(built_on: dict[str, str], tables: list[Any]) -> bool:
    """True when a table the note was built on has since been replaced by one that differs."""
    return any(t.hash != built_on[t.table] for t in tables if t.table in built_on)


def status_line(events: list[dict[str, Any]], steps: dict[str, dict[str, Any]]) -> str:
    """What the page says while an ask works, written from rows and never by the model.

    `steps` is the state of the run being built, or empty when no run has started.
    """
    if steps:
        done = sum(1 for s in steps.values() if s["state"] in ("ran", "reused"))
        if done < len(steps):
            return f"Running step {done + 1} of {len(steps)}"
        return "Checking the result"
    writes = ("save_note", "change_note")
    saves = [e for e in events if e.get("kind") == "tool" and e.get("name") in writes]
    if saves:
        return "Repairing the note"
    return "Reading the tables" if len(events) < 4 else "Writing the note"
