# Which version of the note the page is looking at, with its run, and which one Undo goes back to.
from dataclasses import dataclass
from typing import Any

import psycopg

from api.notes import store as notes
from api.notes.schema import Note
from api.runs import store


@dataclass
class Shown:
    version: int
    note: Note
    run_id: int | None
    status: str  # "building", "current", "draft" or "plan"


@dataclass
class Found:
    """The note's versions and runs, read in two queries. Everything below picks from these."""

    versions: list[tuple[int, str, Note | None]]  # newest first
    runs: list[dict[str, Any]]  # newest first
    undo: tuple[int | None, int | None] = (None, None)  # after Make current: from, back to
    title: str | None = None  # the name the builder gave the note, if any


def load(conn: psycopg.Connection[Any], note_id: str) -> Found:
    versions, undo, title = notes.versions(conn, note_id)
    return Found(versions, store.runs_of(conn, note_id), undo, title)


def _latest(found: Found, status: str) -> tuple[int, Note] | None:
    return next(((n, doc) for n, s, doc in found.versions if s == status and doc), None)


def _run(found: Found, version: int, ok: bool = False, kept: bool = False) -> int | None:
    for r in found.runs:
        if r["version"] == version and (not ok or r["status"] == "ok") and (not kept or r["kept"]):
            return int(r["id"])
    return None


def pick(found: Found) -> Shown | None:
    """The version being built if there is one, else the current one, else the plan."""
    built = _latest(found, "building")
    if built:
        return Shown(built[0], built[1], _run(found, built[0]), "building")
    current = _latest(found, "current")
    if current:
        return Shown(current[0], current[1], _run(found, current[0], ok=True), "current")
    plan = _latest(found, "plan")
    return Shown(plan[0], plan[1], None, "plan") if plan else None


def pick_draft(found: Found) -> Shown | None:
    """The draft that waits, with its run, if there is one."""
    waiting = _latest(found, "draft")
    if waiting is None:
        return None
    return Shown(waiting[0], waiting[1], _run(found, waiting[0], ok=True, kept=True), "draft")


def drafting_run(found: Found) -> int | None:
    """The run of a draft being made right now, if there is one."""
    making = _latest(found, "drafting")
    return _run(found, making[0]) if making else None


def pick_previous(found: Found) -> int | None:
    """The one Undo goes back to: after Make current, the version you were on, else the newest
    older version whose run is still kept."""
    current = _latest(found, "current")
    if current is None:
        return None
    came, was = found.undo
    if came == current[0] and was is not None and _run(found, was, ok=True, kept=True):
        return was
    older = [n for n, s, _ in found.versions if s == "old" and n < current[0]]
    return next((n for n in older if _run(found, n, ok=True, kept=True) is not None), None)


def inputs_of(found: Found, run_id: int | None) -> dict[str, str]:
    return next((dict(r["inputs"]) for r in found.runs if r["id"] == run_id), {})


def of(conn: psycopg.Connection[Any], note_id: str) -> Shown | None:
    return pick(load(conn, note_id))


def draft(conn: psycopg.Connection[Any], note_id: str) -> Shown | None:
    return pick_draft(load(conn, note_id))


def previous(conn: psycopg.Connection[Any], note_id: str) -> int | None:
    return pick_previous(load(conn, note_id))


def for_element(found: Found, element: str) -> Shown | None:
    """The draft, when it has this card, else the version the page shows. A card the draft
    deleted is read from the current run."""
    draft = pick_draft(found)
    if draft is not None and draft.run_id is not None:
        note = draft.note
        ids = {s.id for s in note.steps} | {o.id for o in note.outputs}
        ids |= {c.id for c in note.checks}
        if element in ids:
            return draft
    return pick(found)


def step_of(note: Note, element: str) -> str:
    """An output is the table of its step: the step id behind a card."""
    return next((o.step for o in note.outputs if o.id == element), element)
