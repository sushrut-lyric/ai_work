# The visuals of a note over HTTP: each comes back with its rows. HTTP only.
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from api import db
from api.errors import AppError
from api.notes import store as notes
from api.visuals import drawing, forms
from api.visuals.query import Form, tidy

router = APIRouter(prefix="/api/notes")


class TitleBody(BaseModel):
    title: str = Field(min_length=1, max_length=120)


def _known(note_id: str) -> None:
    with db.connection() as conn:
        if not notes.exists(conn, note_id):
            raise AppError("not_found", "That note is not here. It may have been deleted.")


@router.get("/{note_id}/visuals")
def visuals(note_id: str) -> list[dict[str, Any]]:
    _known(note_id)
    return drawing.draw(note_id)


@router.put("/{note_id}/visuals")
def put_visual(note_id: str, form: Form) -> dict[str, Any]:
    """One form from the page. Refused with the reason when the table cannot draw it."""
    _known(note_id)
    added, refused = forms.add(note_id, [form])
    if refused:
        raise AppError("bad_visual", refused[0]["why"])
    return {"id": added[0]["id"], "visuals": drawing.draw(note_id)}


@router.delete("/{note_id}/visuals/{visual_id}")
def delete_visual(note_id: str, visual_id: str) -> dict[str, Any]:
    _known(note_id)
    gone = forms.remove(note_id, visual_id)
    return {"removed": gone, "visuals": drawing.draw(note_id)}


@router.patch("/{note_id}/visuals/{visual_id}")
def rename_visual(note_id: str, visual_id: str, body: TitleBody) -> dict[str, Any]:
    """A visual's name. Nothing runs again."""
    _known(note_id)
    was = forms.rename(note_id, visual_id, body.title)
    return {"was": was, "visuals": drawing.draw(note_id)}


@router.post("/{note_id}/visuals/preview")
def preview_visual(note_id: str, form: Form) -> dict[str, Any]:
    """The form drawn while the builder picks. Nothing is kept."""
    _known(note_id)
    return drawing.preview(note_id, tidy(form))
