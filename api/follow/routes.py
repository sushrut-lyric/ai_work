# Find out why, over HTTP: the rows a step left out, and a row or a filter followed back. Read only.
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from api import db
from api.errors import AppError
from api.follow import follow as following
from api.follow import left_out as leaving
from api.follow import steps
from api.notes import store as notes
from api.tables import lens as lenses

router = APIRouter(prefix="/api/notes")
WHICH = "Follow one row, one filter, or every row of a check."


class FollowAsk(BaseModel):
    from_: str = Field(alias="from")  # a step, an output, or from phase 5 a check
    row: dict[str, str | None] | None = None
    all: bool = False  # a check only: every row that breaks it
    filter: lenses.Filter | None = None
    table: str | None = None  # only this card upstream, with the builder's lens on top
    lens: lenses.Lens | None = None


def _known(note_id: str) -> None:
    with db.connection() as conn:
        if not notes.exists(conn, note_id):
            raise AppError("not_found", "That note is not here. It may have been deleted.")


@router.get("/{note_id}/left-out/{step}")
def left_out(note_id: str, step: str) -> list[dict[str, Any]]:
    _known(note_id)
    with db.connection() as conn:
        walk = steps.load(conn, note_id, step)
        return leaving.left_out(conn, walk, step)


@router.post("/{note_id}/follow")
def follow(note_id: str, ask: FollowAsk) -> dict[str, Any]:
    if [ask.row is not None, ask.filter is not None, ask.all].count(True) != 1:
        raise AppError("invalid_lens", WHICH)
    _known(note_id)
    with db.connection() as conn:
        walk = steps.load(conn, note_id, ask.from_)
    if ask.all and ask.from_ not in walk.checks:
        raise AppError("invalid_lens", WHICH)
    rule = (
        lenses.Filter()
        if ask.all
        else ask.filter
        if ask.filter is not None
        else following.row_filter(ask.row or {})
    )
    return following.follow(walk, ask.from_, rule, ask.table, ask.lens)
