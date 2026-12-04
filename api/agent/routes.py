# The note API: HTTP only. Start an ask, and read the whole state of the note.
import threading
from typing import Annotated, Any

from fastapi import APIRouter
from pydantic import BaseModel, StringConstraints

from api import db, settings
from api.agent import loop, prompt, state, store
from api.errors import AppError
from api.tables import store as tables

router = APIRouter(prefix="/api/notes")
NOT_FOUND = "That note is not here."


class AskBody(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    attached: list[Any] = []  # phase 2: what the builder pointed at. Accepted, not used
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
            conn, note_id, body.text, body.attached, settings.MODEL, prompt.skill_version()
        )
    threading.Thread(target=loop.answer, args=(ask_id,), daemon=True).start()
    return {"ask_id": ask_id}


@router.get("/{note_id}")
def get_note(note_id: str) -> dict[str, Any]:
    known(note_id)
    with db.connection() as conn:
        return state.note_state(conn, note_id)
