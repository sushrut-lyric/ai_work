# The versions API: HTTP only. The list of a note's versions, and making one current again.
from typing import Any

from fastapi import APIRouter

from api import db
from api.agent.routes import idle, known
from api.changes import versions

router = APIRouter(prefix="/api/notes")


@router.get("/{note_id}/versions")
def list_versions(note_id: str) -> list[dict[str, Any]]:
    with db.connection() as conn:
        known(conn, note_id)
    return versions.versions(note_id)


@router.post("/{note_id}/versions/{n}/current")
def make_current(note_id: str, n: int) -> dict[str, Any]:
    """Nothing is deleted: the version that was current stays in the list, and Undo returns."""
    idle(note_id, no_draft=True)
    return versions.make_current(note_id, n)
