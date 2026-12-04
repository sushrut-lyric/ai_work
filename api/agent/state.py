# The whole state of one note, as GET /api/notes/{id} sends it (POC-PLAN 5.8).
from typing import Any

import psycopg

from api.agent import progress, store
from api.notes import store as notes
from api.notes.view import build_view
from api.runs import store as runs
from api.tables import intake
from api.tables import store as tables_store


def note_state(conn: psycopg.Connection[Any], note_id: str) -> dict[str, Any]:
    tables = [intake.as_table(r) for r in tables_store.list_tables(conn)]
    ask = store.running(conn, note_id)
    built, current = notes.building(conn, note_id), notes.current(conn, note_id)
    shown, status, run_id = (
        (built, "building", runs.run_of_building(conn, note_id))
        if built
        else (current, "current", runs.run_of_current(conn, note_id))
    )
    run = runs.state_of(conn, run_id) if run_id else {}
    return {
        "note": build_view(shown[1], run, tables, status) if shown else None,
        "draft": None,
        "version": shown[0] if shown else None,
        "can_undo": notes.has_older(conn, note_id),
        "stale": _stale(conn, run_id, tables) if not built else False,
        "busy": _busy(ask, run) if ask else None,
        "chat": store.chat(conn, note_id),
    }


def _busy(ask: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    line = progress.status_line(ask["events"], run.get("steps", {}))
    return {"ask_id": ask["id"], "text": ask["text"], "status": line}


def _stale(conn: psycopg.Connection[Any], run_id: int | None, tables: list[Any]) -> bool:
    """True when a table the note was built on has since been replaced by one that differs."""
    if run_id is None:
        return False
    built_on = runs.inputs_of(conn, run_id)
    return any(t.hash != built_on[t.table] for t in tables if t.table in built_on)
