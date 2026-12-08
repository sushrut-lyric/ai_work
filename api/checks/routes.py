# A check from Explore over HTTP (G12): what fits a column, a try that keeps nothing, and Add.
from typing import Any

from fastapi import APIRouter
from psycopg import sql
from pydantic import BaseModel, Field

from api import db
from api.agent.routes import idle
from api.changes import direct
from api.checks import suggest as suggesting
from api.checks.rules import Rule, written
from api.errors import AppError
from api.runs import shown
from api.runs.validate import sql_problem
from api.visuals.drawing import place

router = APIRouter(prefix="/api/notes")


class TryBody(BaseModel):
    on: str  # an input (t_<name>), a step or an output
    rule: Rule


class AddBody(TryBody):
    title: str = Field(min_length=1, max_length=200)


@router.get("/{note_id}/checks/suggest")
def suggest(note_id: str, on: str, column: str) -> list[dict[str, Any]]:
    """The checks that fit the column, each tried: passes now, or fails on N rows."""
    idle(note_id)
    offered = suggesting.suggest(note_id, on, column)
    return [
        o | {k: v for k, v in _tried(note_id, TryBody(on=on, rule=o["rule"])).items() if k != "sql"}
        for o in offered
    ]


@router.post("/{note_id}/checks/try")
def try_check(note_id: str, body: TryBody) -> dict[str, Any]:
    """The check's SQL, run as the runner on the run the page shows: passes now, or fails on N
    rows. Nothing is kept."""
    idle(note_id)
    return _tried(note_id, body)


@router.post("/{note_id}/checks")
def add_check(note_id: str, body: AddBody) -> dict[str, Any]:
    """A new version with the check, current at once. Nothing runs again. Undo goes back."""
    idle(note_id, no_draft=True)
    tried = _tried(note_id, body)
    version, check_id = direct.add_check(note_id, body.on, body.title, tried["sql"])
    return {"version": version, "id": check_id}


def _tried(note_id: str, body: TryBody) -> dict[str, Any]:
    with db.connection() as conn:
        where = place(conn, note_id, shown.load(conn, note_id), body.on)
    if isinstance(where, str):
        raise AppError("bad_check", where)
    run_id, table, columns = where
    title, query = written(body.rule, table, columns)
    problem = sql_problem(query, {table})
    if problem:
        raise AppError("bad_check", problem)
    with db.as_runner(f"r_{run_id}") as conn:
        found = conn.execute(sql.SQL("select count(*) from ({}) q").format(sql.SQL(query)))
        row = found.fetchone()
    rows = int(row[0]) if row else 0
    return {"title": title, "sql": query, "passed": rows == 0, "rows": rows}
