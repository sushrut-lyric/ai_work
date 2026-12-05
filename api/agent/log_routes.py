# The ask log page: what the agent did about one ask, for the person looking into a bad answer.
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from api import db
from api.agent import log_page, store
from api.errors import AppError

debug = APIRouter(prefix="/debug")


@debug.get("/asks/{ask_id}", response_class=HTMLResponse)
def ask_log(ask_id: int) -> str:
    with db.connection() as conn:
        found = store.record(conn, ask_id)
    if found is None:
        raise AppError("not_found", "That ask is not here.")
    return log_page.render(found)
