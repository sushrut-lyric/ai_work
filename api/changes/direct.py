# What a builder does without the agent: rename, add or remove a check, build or discard a plan.
from typing import Any

from api import db
from api.changes import drafts
from api.changes.ops import Change, apply
from api.errors import AppError
from api.notes import names
from api.notes import store as notes
from api.notes.schema import Check, Note
from api.runs import runner, schemas
from api.tables import intake
from api.tables import store as tables

NO_NOTE = "There is no note to change yet."
UNTITLED = "Untitled transform"
NO_PLAN = "There is no plan to build. Turn on Plan first and ask again."
NO_CHECK = "That check is not in the note."
NOT_BUILT = "Nothing is built yet. Tell the agent the check, and it adds it with the build."
SAME_TITLE = "A check with this name is in the note already. Change the name."


def rename(note_id: str, element: str, name: str) -> str:
    """Writes the name into the current version. No version is made and nothing runs.
    The note's own name can change at any stage, the empty note included (G3)."""
    with db.connection() as conn:
        found = notes.current(conn, note_id)
        if element == names.NOTE:
            return _rename_note(conn, note_id, found, name)
        if found is None:
            raise AppError("not_found", NO_NOTE)
        changed, was = names.rename(found[1], element, name)
        notes.set_doc(conn, note_id, found[0], changed)
    return was


def _rename_note(conn: Any, note_id: str, found: tuple[int, Note] | None, name: str) -> str:
    title = name.strip()
    if not title:
        raise AppError("bad_name", "A name cannot be empty.")
    was = notes.title_of(conn, note_id) or (found[1].title if found else UNTITLED)
    notes.set_title(conn, note_id, title)
    if found is not None:  # the agent reads the title from the note
        notes.set_doc(conn, note_id, found[0], found[1].model_copy(update={"title": title}))
    return was


def remove_check(note_id: str, check_id: str) -> int:
    """A new version without the check, current at once. Every step is copied, none runs again."""
    note, _ = _current(note_id)
    if all(c.id != check_id for c in note.checks):
        raise AppError("not_found", NO_CHECK)
    return _checks_only(note_id, [], [check_id], "without the check")


def add_check(note_id: str, on: str, title: str, sql: str) -> tuple[int, str]:
    """A check written by rule from Explore (G12): direct like removing one, a new version at once,
    no step runs again, Undo as for any version. The agent's way stays a draft (G9)."""
    note, _ = _current(note_id, NOT_BUILT)
    if any(c.title.strip().lower() == title.strip().lower() for c in note.checks):
        raise AppError("bad_check", SAME_TITLE)
    numbers = [int(c.id[1:]) for c in note.checks if c.id[1:].isdigit()]
    check = Check(id=f"c{max(numbers, default=0) + 1}", on=on, title=title.strip(), sql=sql)
    return _checks_only(note_id, [check], [], "with the check"), check.id


def _current(note_id: str, missing: str = NO_NOTE) -> tuple[Note, int]:
    with db.connection() as conn:
        found = notes.current(conn, note_id)
    if found is None:
        raise AppError("not_found", missing)
    return found[1], found[0]


def _checks_only(note_id: str, put: list[Check], delete: list[str], how: str) -> int:
    note, _ = _current(note_id)
    with db.connection() as conn:
        on_hand = [intake.as_table(r) for r in tables.list_tables(conn, note_id)]
    change = Change(
        say="",
        put_steps=[],
        delete_steps=[],
        put_outputs=[],
        delete_outputs=[],
        put_checks=put,
        delete_checks=delete,
        put_assumptions=[],
    )
    made = drafts.make(note_id, None, apply(note, change)[0], on_hand)
    if not made.ok:
        raise AppError("run_failed", f"The note could not be copied {how}. Try again.")
    return made.version


def build_plan(note_id: str) -> int:
    """Runs the plan as a first build. It becomes current, or failed with the database's words."""
    with db.connection() as conn:
        plan = notes.building(conn, note_id, "plan")
        on_hand = [intake.as_table(r) for r in tables.list_tables(conn, note_id)]
        if plan is None:
            raise AppError("not_found", NO_PLAN)
        notes.set_status(conn, note_id, plan[0], "building")
    ran = runner.run_version(note_id, plan[0], plan[1], on_hand, None)
    with db.connection() as conn:
        if ran.ok:
            notes.make_current(conn, note_id, plan[0])
        else:
            notes.set_status(conn, note_id, plan[0], "failed")
    schemas.prune(note_id)
    if not ran.ok:
        raise AppError("run_failed", "The plan did not build. Ask the agent what went wrong.")
    return plan[0]


def discard_plan(note_id: str) -> None:
    with db.connection() as conn:
        plan = notes.building(conn, note_id, "plan")
        if plan is None:
            raise AppError("not_found", NO_PLAN)
        notes.set_status(conn, note_id, plan[0], "rejected")
