# What a builder does without the agent: rename, remove a check, build or discard a plan.
from api import db
from api.changes import drafts
from api.changes.ops import Change, apply
from api.errors import AppError
from api.notes import names
from api.notes import store as notes
from api.runs import runner, schemas
from api.tables import intake
from api.tables import store as tables

NO_NOTE = "There is no note to change yet."
NO_PLAN = "There is no plan to build. Turn on Plan first and ask again."
NO_CHECK = "That check is not in the note."


def rename(note_id: str, element: str, name: str) -> str:
    """Writes the name into the current version. No version is made and nothing runs."""
    with db.connection() as conn:
        found = notes.current(conn, note_id)
        if found is None:
            raise AppError("not_found", NO_NOTE)
        changed, was = names.rename(found[1], element, name)
        notes.set_doc(conn, note_id, found[0], changed)
    return was


def remove_check(note_id: str, check_id: str) -> int:
    """A new version without the check, current at once. Every step is copied, none runs again."""
    with db.connection() as conn:
        found = notes.current(conn, note_id)
        on_hand = [intake.as_table(r) for r in tables.list_tables(conn)]
    if found is None:
        raise AppError("not_found", NO_NOTE)
    if all(c.id != check_id for c in found[1].checks):
        raise AppError("not_found", NO_CHECK)
    gone = Change(
        say="",
        put_steps=[],
        delete_steps=[],
        put_outputs=[],
        delete_outputs=[],
        put_checks=[],
        delete_checks=[check_id],
        put_assumptions=[],
    )
    made = drafts.make(note_id, None, apply(found[1], gone)[0], on_hand)
    if not made.ok:
        raise AppError("run_failed", "The note could not be copied without the check. Try again.")
    return made.version


def build_plan(note_id: str) -> int:
    """Runs the plan as a first build. It becomes current, or failed with the database's words."""
    with db.connection() as conn:
        plan = notes.building(conn, note_id, "plan")
        on_hand = [intake.as_table(r) for r in tables.list_tables(conn)]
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
