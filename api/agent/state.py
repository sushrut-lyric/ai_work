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

RUN_WITH = "the last run"  # a run's comparison made by Run, not by a draft


def note_state(conn: psycopg.Connection[Any], note_id: str) -> dict[str, Any]:
    """Six queries, whatever the state: the database can be far away, so each trip counts."""
    tables = [intake.as_table(r) for r in tables_store.list_tables(conn, note_id)]
    chat = store.chat(conn, note_id)
    ask = next(({**c} for c in chat if c["status"] == "running"), None)
    for c in chat:
        del c["events"]
    found = shown_runs.load(conn, note_id)
    shown = shown_runs.pick(found)
    building = shown is not None and shown.status == "building"
    waiting = shown_runs.pick_draft(found) if shown and not building else None
    # A draft being made, or else any run going: a press of Run shows its steps the same way
    drafting = shown_runs.drafting_run(found) or _running(found)
    run_id = shown.run_id if shown else None
    draft_run = waiting.run_id if waiting else None
    against = _run_before(found, shown)
    ids = [i for i in (run_id, draft_run, drafting, against) if i is not None]
    states = runs.states_of(conn, ids) if ids else {}
    run = states.get(run_id, {}) if run_id else {}
    if shown and shown.status == "plan":
        run = validate.planned(shown.note, [t.table for t in tables])
    draft = None
    if shown and waiting and draft_run is not None:
        base = (shown.note, run)
        compared = _compare_of(found, draft_run)
        draft = build_view(waiting.note, states[draft_run], tables, "draft", base, compared)
    busy_run = states.get(drafting, {}) if drafting else run if building else {}
    return {
        "note": _note_view(found, shown, run, states.get(against or 0), tables) if shown else None,
        "draft": draft,
        "title": found.title or (shown.note.title if shown else None),
        "version": shown.version if shown else None,
        "can_undo": draft is None and shown_runs.pick_previous(found) is not None,
        "stale": _stale(shown_runs.inputs_of(found, run_id), tables) if not building else None,
        "busy": _busy(ask, busy_run) if ask else None,
        "chat": chat,
    }


def _busy(ask: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    line = status_line(ask["events"], run.get("steps", {}))
    return {"ask_id": ask["id"], "text": ask["text"], "status": line}


def _stale(built_on: dict[str, str], tables: list[Any]) -> list[str] | None:
    """The tables the note was built on that have since been replaced by ones that differ."""
    changed = [t.id for t in tables if t.table in built_on and t.hash != built_on[t.table]]
    return changed or None


def _running(found: shown_runs.Found) -> int | None:
    return next((int(r["id"]) for r in found.runs if r["status"] == "running"), None)


def _compare_of(found: shown_runs.Found, run_id: int | None) -> dict[str, Any] | None:
    return next((r["compare"] for r in found.runs if r["id"] == run_id), None)


def _run_before(found: shown_runs.Found, shown: shown_runs.Shown | None) -> int | None:
    """The run a Run on new data was compared with, while its result is the one shown."""
    compared = _compare_of(found, shown.run_id) if shown and shown.status == "current" else None
    return int(compared["against"]) if compared and compared["with"] == RUN_WITH else None


def _note_view(
    found: shown_runs.Found,
    shown: shown_runs.Shown,
    run: dict[str, Any],
    before: dict[str, Any] | None,
    tables: list[Any],
) -> dict[str, Any]:
    """After a Run on new data, the note is marked against the run before: what moved."""
    compared = _compare_of(found, shown.run_id)
    if before is None or compared is None:
        return build_view(shown.note, run, tables, shown.status)
    return build_view(shown.note, run, tables, "current", (shown.note, before), compared)


def status_line(events: list[dict[str, Any]], steps: dict[str, dict[str, Any]]) -> str:
    """What the page says while an ask works, written from rows and never by the model.

    `steps` is the state of the run being built, or empty when no run has started.
    """
    if steps:
        done = sum(1 for s in steps.values() if s["state"] in ("ran", "reused"))
        if done < len(steps):
            return f"Running step {done + 1} of {len(steps)}"
        return "Checking the result"
    if events and events[-1].get("kind") == "compare":
        return "Comparing with the last run"
    writes = ("save_note", "change_note")
    saves = [e for e in events if e.get("kind") == "tool" and e.get("name") in writes]
    if saves:
        return "Repairing the note"
    return "Reading the tables" if len(events) < 4 else "Writing the note"
