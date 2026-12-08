# The draft: a changed note that has run and waits. Made, replaced, accepted or rejected here.
from dataclasses import dataclass
from typing import Any

import psycopg

from api import db
from api.changes.ops import only_checks
from api.compare import compare
from api.compare import store as compare_store
from api.errors import AppError
from api.notes import store as notes
from api.notes.schema import Note
from api.runs import runner, schemas
from api.runs import store as runs
from api.tables.schema import Table

NO_DRAFT = "There is no draft to decide on."


@dataclass
class Made:
    version: int
    run_id: int
    ok: bool
    draft: bool  # False for the builder's own change to checks: current at once


def base(conn: psycopg.Connection[Any], note_id: str) -> tuple[int, Note] | None:
    """What a change applies to: the draft if one waits, else the current version."""
    return notes.building(conn, note_id, "draft") or notes.current(conn, note_id)


def make(note_id: str, ask_id: int | None, note: Note, tables: list[Table]) -> Made:
    """Runs the changed note, copying every step whose SQL and inputs did not change.

    The builder's own change to checks alone (no ask), with no draft waiting, becomes current
    at once: no data changes. Every change the agent makes is a draft until Accept (G9).
    """
    with db.connection() as conn:
        current = notes.current(conn, note_id)
        waiting = notes.building(conn, note_id, "draft")
        if current is None:
            raise AppError("not_found", "There is no note to change yet.")
        direct = ask_id is None and waiting is None and only_checks(current[1], note)
        copy_from = runs.kept_run_of(conn, note_id, waiting[0]) if waiting else None
        copy_from = copy_from or runs.run_of_current(conn, note_id)
        status = "building" if direct else "drafting"
        version = notes.create_version(conn, note_id, note, ask_id, status)
    ran = runner.run_version(note_id, version, note, tables, copy_from)
    if ran.ok and not direct:
        _compare_with_current(note_id, note, ran.run_id)
    with db.connection() as conn:
        if not ran.ok:
            notes.set_status(conn, note_id, version, "failed")
        elif direct:
            notes.make_current(conn, note_id, version, undo_to=current[0])
        else:
            if waiting:
                _drop(conn, note_id, waiting[0], "replaced")
            notes.set_status(conn, note_id, version, "draft")
    schemas.prune(note_id)
    return Made(version, ran.run_id, ran.ok, not direct)


def _compare_with_current(note_id: str, note: Note, run_id: int) -> None:
    """The draft's outputs against the current version's, row by row, in the database."""
    with db.connection() as conn:
        current = notes.current(conn, note_id)
        base_run = runs.run_of_current(conn, note_id)
        if current is None or base_run is None:
            return
        states = runs.states_of(conn, [base_run, run_id])
    found = compare.compare_runs(
        compare.Side(base_run, current[1], states[base_run]),
        compare.Side(run_id, note, states[run_id]),
        "now",
    )
    with db.connection() as conn:
        compare_store.set_compare(conn, run_id, found)


def accept(note_id: str) -> int:
    """The draft becomes current. It has already run, so nothing runs again.

    The tables of runs no longer kept are dropped by `tidy`, after the builder has the answer.
    """
    return _decide(note_id, "current")


def reject(note_id: str) -> int:
    """The draft is set aside. The current version is as it was. `tidy` drops its tables."""
    return _decide(note_id, "rejected")


def tidy(note_id: str) -> None:
    """Drops the schemas of runs no longer kept. Slow on a far database, so it runs last."""
    schemas.prune(note_id)


def _decide(note_id: str, status: str) -> int:
    with db.connection() as conn:
        waiting = notes.building(conn, note_id, "draft")
        if waiting is None:
            raise AppError("not_found", NO_DRAFT)
        if status == "current":
            now = notes.current(conn, note_id)
            notes.make_current(conn, note_id, waiting[0], undo_to=now[0] if now else None)
        else:
            notes.set_status(conn, note_id, waiting[0], status)
    return waiting[0]


def _drop(conn: psycopg.Connection[Any], note_id: str, version: int, status: str) -> None:
    run_id = runs.kept_run_of(conn, note_id, version)
    notes.set_status(conn, note_id, version, status)
    if run_id is not None:
        schemas.drop([f"r_{run_id}"])
