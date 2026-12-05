# The note API: HTTP only. Start an ask, read the whole state of the note, undo, decide on a draft.
import threading
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, StringConstraints

from api import db, settings
from api.agent import log_page, state, store
from api.agent.ask import loop
from api.agent.tools import skill_files
from api.changes import drafts
from api.errors import AppError
from api.notes import store as notes
from api.runs.shown import previous
from api.tables import store as tables

router = APIRouter(prefix="/api/notes")
debug = APIRouter(prefix="/debug")
NOT_FOUND = "That note is not here."


class AskBody(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    attached: list[Any] = []  # what the builder pointed at with @: a step, a line, a check, a group
    plan_first: bool = False  # phase 2


def known(note_id: str) -> None:
    if note_id != settings.NOTE_ID:
        raise AppError("not_found", NOT_FOUND)


@router.post("/{note_id}/asks")
def start_ask(note_id: str, body: AskBody) -> dict[str, int]:
    known(note_id)
    with db.connection() as conn:
        if tables.count(conn) == 0:
            raise AppError("table_missing", "Upload a table first, then say what you need.")
        ask_id = store.create(
            conn, note_id, body.text, body.attached, settings.MODEL, skill_files.version()
        )
    threading.Thread(target=loop.answer, args=(ask_id,), daemon=True).start()
    return {"ask_id": ask_id}


@router.get("/{note_id}")
def get_note(note_id: str) -> dict[str, Any]:
    known(note_id)
    with db.connection() as conn:
        return state.note_state(conn, note_id)


@router.post("/{note_id}/undo")
def undo(note_id: str) -> dict[str, int]:
    """Back to the previous version. A note is only ever read again, so nothing is rebuilt."""
    known(note_id)
    with db.connection() as conn:
        if store.running(conn, note_id):
            raise AppError("busy", "The agent is working. Undo when it has finished.")
        if notes.building(conn, note_id, "draft"):
            raise AppError("busy", "A draft waits. Accept or reject it first.")
        n = previous(conn, note_id)
        if n is None:
            raise AppError("not_found", "There is no earlier version to go back to.")
        notes.make_current(conn, note_id, n)
    return {"version": n}


@router.post("/{note_id}/draft/accept")
def accept_draft(note_id: str, after: BackgroundTasks) -> dict[str, int]:
    """The draft becomes the current version. It has run already, so nothing runs again."""
    _idle(note_id)
    version = drafts.accept(note_id)
    after.add_task(drafts.tidy, note_id)
    return {"version": version}


@router.post("/{note_id}/draft/reject")
def reject_draft(note_id: str, after: BackgroundTasks) -> dict[str, int]:
    _idle(note_id)
    version = drafts.reject(note_id)
    after.add_task(drafts.tidy, note_id)
    return {"version": version}


def _idle(note_id: str) -> None:
    known(note_id)
    with db.connection() as conn:
        if store.running(conn, note_id):
            raise AppError("busy", "The agent is working. Decide when it has finished.")


@debug.get("/asks/{ask_id}", response_class=HTMLResponse)
def ask_log(ask_id: int) -> str:
    """What the agent did about one ask, for the person looking into a bad answer."""
    with db.connection() as conn:
        found = store.record(conn, ask_id)
    if found is None:
        raise AppError("not_found", "That ask is not here.")
    return log_page.render(found)
