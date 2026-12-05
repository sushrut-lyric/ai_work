# The notes of the workspace: HTTP only. List them, and make a new empty one.
from typing import Any

from fastapi import APIRouter

from api import db
from api.notes import store

router = APIRouter(prefix="/api/notes")
UNTITLED = "Untitled transform"


@router.get("")
def list_notes() -> list[dict[str, Any]]:
    with db.connection() as conn:
        return [n | {"title": n["title"] or UNTITLED} for n in store.list_notes(conn)]


@router.post("")
def new_note() -> dict[str, Any]:
    with db.connection() as conn:
        return {"id": store.create_note(conn), "title": UNTITLED}
