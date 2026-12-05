# The whole state of one note, as GET /api/notes/{id} sends it (POC-PLAN 5.8).
from typing import Any

import psycopg

from api.agent import store
from api.notes import store as notes
from api.notes.view import build_view
from api.runs import store as runs
from api.runs.shown import of as shown_of
from api.runs.shown import previous
from api.tables import intake
from api.tables import store as tables_store


def note_state(conn: psycopg.Connection[Any], note_id: str) -> dict[str, Any]:
    tables = [intake.as_table(r) for r in tables_store.list_tables(conn)]
    ask = store.running(conn, note_id)
    shown = shown_of(conn, note_id)
    run_id = shown.run_id if shown else None
    run = runs.state_of(conn, run_id) if run_id else {}
    building = shown is not None and shown.status == "building"
    draft = _draft(conn, note_id, tables, shown.note, run) if shown and not building else None
    drafting = runs.run_of_building(conn, note_id, "drafting")
    busy_run = runs.state_of(conn, drafting) if drafting else run
    return {
        "note": build_view(shown.note, run, tables, shown.status) if shown else None,
        "draft": draft,
        "version": shown.version if shown else None,
        "can_undo": draft is None and previous(conn, note_id) is not None,
        "stale": _stale(conn, run_id, tables) if not building else False,
        "busy": _busy(ask, busy_run if drafting or building else {}) if ask else None,
        "chat": store.chat(conn, note_id),
    }


def _draft(
    conn: psycopg.Connection[Any], note_id: str, tables: list[Any], base: Any, run: dict[str, Any]
) -> dict[str, Any] | None:
    """The draft's view, marked against the current version, if a draft waits."""
    waiting = notes.building(conn, note_id, "draft")
    run_id = runs.kept_run_of(conn, note_id, waiting[0]) if waiting else None
    if waiting is None or run_id is None:
        return None
    return build_view(waiting[1], runs.state_of(conn, run_id), tables, "draft", (base, run))


def _busy(ask: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    line = status_line(ask["events"], run.get("steps", {}))
    return {"ask_id": ask["id"], "text": ask["text"], "status": line}


def _stale(conn: psycopg.Connection[Any], run_id: int | None, tables: list[Any]) -> bool:
    """True when a table the note was built on has since been replaced by one that differs."""
    if run_id is None:
        return False
    built_on = runs.inputs_of(conn, run_id)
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
