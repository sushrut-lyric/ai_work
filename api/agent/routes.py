# The note API: HTTP only. Ask, read the state, undo, decide on a draft or a plan, and the
# direct actions: rename, remove a check, delete the note.
import threading
from typing import Annotated, Any, Literal

import psycopg
from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel, StringConstraints

from api import db, settings
from api.agent import forget, state, store
from api.agent.ask import loop
from api.agent.tools import skill_files
from api.changes import direct, drafts
from api.errors import AppError
from api.notes import store as notes
from api.runs.shown import previous
from api.tables import store as tables

router = APIRouter(prefix="/api/notes")
NOT_FOUND = "That note is not here. It may have been deleted."
WORKING = "The agent is working. Try again when it has finished."
DRAFT_WAITS = "A draft waits. Accept or reject it first."

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class AskBody(BaseModel):
    text: Text
    attached: list[Any] = []  # what the builder pointed at with @: a step, a line, a check, a group
    plan_first: bool = False  # keep the first note as a plan, and run nothing
    steps: Literal["fewest", "clear"] = "clear"  # Fewer steps, or More steps: one idea each (G8)


class NameBody(BaseModel):
    id: str  # "note", a group id, or a step, output or check id
    name: Text


def known(conn: psycopg.Connection[Any], note_id: str) -> None:
    if not notes.exists(conn, note_id):
        raise AppError("not_found", NOT_FOUND)


def idle(note_id: str, no_draft: bool = False) -> None:
    """The note exists, the agent is not working on it and, when asked, no draft waits."""
    with db.connection() as conn:
        known(conn, note_id)
        if store.running(conn, note_id):
            raise AppError("busy", WORKING)
        if no_draft and notes.building(conn, note_id, "draft"):
            raise AppError("busy", DRAFT_WAITS)


@router.post("/{note_id}/asks")
def start_ask(note_id: str, body: AskBody) -> dict[str, int]:
    with db.connection() as conn:
        known(conn, note_id)
        if tables.count(conn, note_id) == 0:
            raise AppError("table_missing", "Upload a table first, then say what you need.")
        version = skill_files.version()
        ask_id = store.create(
            conn,
            note_id,
            body.text,
            body.attached,
            settings.MODEL,
            version,
            body.plan_first,
            body.steps,
        )
    threading.Thread(target=loop.answer, args=(ask_id,), daemon=True).start()
    return {"ask_id": ask_id}


@router.get("/{note_id}")
def get_note(note_id: str) -> dict[str, Any]:
    with db.connection() as conn:
        known(conn, note_id)
        return state.note_state(conn, note_id)


@router.delete("/{note_id}")
def delete_note(note_id: str) -> dict[str, bool]:
    idle(note_id)
    forget.delete_note(note_id)
    return {"ok": True}


@router.delete("/{note_id}/content")
def clear_note(note_id: str) -> dict[str, bool]:
    """Clear this note: everything in it goes, after a confirm on the page. No Undo."""
    idle(note_id)
    forget.clear_note(note_id)
    return {"ok": True}


@router.post("/{note_id}/undo")
def undo(note_id: str) -> dict[str, int]:
    """Back to the previous version. A note is only ever read again, so nothing is rebuilt."""
    idle(note_id, no_draft=True)
    with db.connection() as conn:
        n = previous(conn, note_id)
        if n is None:
            raise AppError("not_found", "There is no earlier version to go back to.")
        notes.make_current(conn, note_id, n)
        notes.clear_undo(conn, note_id)  # from here Undo walks back by number
    return {"version": n}


@router.post("/{note_id}/draft/accept")
def accept_draft(note_id: str, after: BackgroundTasks) -> dict[str, int]:
    """The draft becomes the current version. It has run already, so nothing runs again."""
    idle(note_id)
    version = drafts.accept(note_id)
    after.add_task(drafts.tidy, note_id)
    return {"version": version}


@router.post("/{note_id}/draft/reject")
def reject_draft(note_id: str, after: BackgroundTasks) -> dict[str, int]:
    idle(note_id)
    version = drafts.reject(note_id)
    after.add_task(drafts.tidy, note_id)
    return {"version": version}


@router.post("/{note_id}/plan/build")
def build_plan(note_id: str) -> dict[str, int]:
    """The plan runs now, as a first build, and answers when it is done."""
    idle(note_id)
    return {"version": direct.build_plan(note_id)}


@router.post("/{note_id}/plan/discard")
def discard_plan(note_id: str) -> dict[str, bool]:
    idle(note_id)
    direct.discard_plan(note_id)
    return {"ok": True}


@router.patch("/{note_id}/names")
def rename(note_id: str, body: NameBody) -> dict[str, str]:
    """A name is not SQL: it is written into the current version, and nothing runs."""
    idle(note_id, no_draft=True)
    return {"was": direct.rename(note_id, body.id, body.name)}


@router.delete("/{note_id}/checks/{check_id}")
def remove_check(note_id: str, check_id: str) -> dict[str, int]:
    """A new version without the check, current at once. Undo brings it back."""
    idle(note_id, no_draft=True)
    return {"version": direct.remove_check(note_id, check_id)}
