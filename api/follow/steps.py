# The steps of the shown run, as follow and Left out read them: tables, columns, reads, carries.
from dataclasses import dataclass
from typing import Any

import psycopg

from api.errors import AppError
from api.follow import store
from api.follow.carries import Carried, carries
from api.notes.schema import step_sql
from api.runs import shown
from api.runs import store as runs
from api.tables import store as tables

NOT_RUN = "This step has no rows yet. It has not run."


@dataclass
class Step:
    id: str
    table: str
    reads: list[str]  # the tables its SQL reads, by name
    carries: Carried


@dataclass
class Walk:
    run_id: int
    steps: list[Step]  # in the order of the note: only the steps that ran
    ids: dict[str, str]  # a table name to its card: a step id, or t_<name> for an input
    columns: dict[str, list[dict[str, Any]]]  # a table name to its columns: name and type
    outputs: dict[str, str]  # an output to the step it is
    checks: dict[str, tuple[str, list[str]]]  # a check that ran: its SQL and the tables it reads

    @property
    def schema(self) -> str:
        return f"r_{self.run_id}"

    def names(self, table: str) -> list[str]:
        return [c["name"] for c in self.columns.get(table, [])]

    def step(self, element: str) -> Step:
        """A step, or the step an output is."""
        step_id = self.outputs.get(element, element)
        found = next((s for s in self.steps if s.id == step_id), None)
        if found is None:
            raise AppError("not_found", NOT_RUN)
        return found


def load(conn: psycopg.Connection[Any], note_id: str, element: str) -> Walk:
    """The run that has this card, as the rows call picks it. What each step carries is worked
    out the first time it is needed and kept with the run step."""
    picked = shown.for_element(shown.load(conn, note_id), element)
    if picked is None or picked.run_id is None:
        raise AppError("not_found", NOT_RUN)
    state = runs.state_of(conn, picked.run_id)
    ran = state["steps"]
    done = [s for s in picked.note.steps if ran.get(s.id, {}).get("state") in ("ran", "reused")]
    columns = {t["name"]: list(t["columns"]) for t in tables.list_tables(conn, note_id)}
    columns |= {s.table: list(ran[s.id]["columns"]) for s in done}
    columns_of = {table: [c["name"] for c in cs] for table, cs in columns.items()}
    ids = {name: f"t_{name}" for name in columns} | {s.table: s.id for s in done}
    kept = store.carries_of(conn, picked.run_id)
    worked: dict[str, Any] = {}
    for s in done:
        if kept.get(s.id) is None:
            worked[s.id] = carries(step_sql(s), columns_of[s.table], columns_of)
    if worked:
        store.set_carries(conn, picked.run_id, worked)
    steps = [
        Step(s.id, s.table, list(ran[s.id]["reads"]), _carried(worked.get(s.id, kept.get(s.id))))
        for s in done
    ]
    outputs = {o.id: o.step for o in picked.note.outputs}
    checks = {
        c.id: (c.sql.strip().rstrip(";"), list(state["checks"][c.id]["reads"] or []))
        for c in picked.note.checks
        if state["checks"].get(c.id, {}).get("state") in ("passed", "failed")
    }
    return Walk(picked.run_id, steps, ids, columns, outputs, checks)


def _carried(found: Any) -> Carried:
    """Kept as JSON, a pair comes back as a list."""
    return {k: (v[0], v[1]) for k, v in (found or {}).items()}
