# Draws a note's visuals on the run the page shows: one server-written query each, as the runner.
from decimal import Decimal
from typing import Any

import psycopg

from api import db
from api.runs import shown
from api.runs import store as runs
from api.tables import intake
from api.tables import store as tables_store
from api.visuals import store
from api.visuals.query import Form, problems, visual_sql

NOT_BUILT = "Nothing is built yet, so there is nothing to draw."
GONE = "This card is not in the note any more."
NOT_RUN = "This step has no rows yet. It has not run."
NOT_READ = "This note does not read this table, so it is not drawn here."


def place(
    conn: psycopg.Connection[Any], note_id: str, found: shown.Found, on: str
) -> tuple[int, str, list[dict[str, Any]]] | str:
    """The run, the table in its schema and the columns a visual on this card reads, or why not."""
    picked = shown.for_element(found, on)
    if picked is None or picked.run_id is None:
        return NOT_BUILT
    state = runs.state_of(conn, picked.run_id)
    if on.startswith("t_"):
        name = on.removeprefix("t_")
        read = {t for p in ("steps", "checks") for s in state[p].values() for t in s["reads"]}
        rows = [r for r in tables_store.list_tables(conn, note_id) if r["name"] == name]
        table = intake.as_table(rows[0]) if rows else None
        if table is None or name not in read:
            return NOT_READ
        return picked.run_id, name, [c.model_dump() for c in table.columns]
    step = shown.step_of(picked.note, on)
    if step not in {s.id for s in picked.note.steps}:
        return GONE
    ran = state["steps"].get(step)
    if ran is None or ran["state"] not in ("ran", "reused"):
        return NOT_RUN
    return picked.run_id, ran["table"], ran["columns"]


def draw(note_id: str) -> list[dict[str, Any]]:
    """Every visual with its rows, or ok false and why when its table or a column is gone."""
    with db.connection() as conn:
        forms = store.visuals_of(conn, note_id)
        found = shown.load(conn, note_id)
        placed = [place(conn, note_id, found, v["on"]) for v in forms]
    drawn: list[dict[str, Any]] = []
    by_run: dict[int, list[tuple[int, str]]] = {}  # one transaction a run, not one a visual
    for n, (v, where) in enumerate(zip(forms, placed, strict=True)):
        form = Form.model_validate({k: v.get(k) for k in Form.model_fields})
        why = where if isinstance(where, str) else problems(form, where[2])
        drawn.append({**v, "ok": why is None, "why": why, "rows": []})
        if why is None and not isinstance(where, str):
            by_run.setdefault(where[0], []).append((n, visual_sql(form, where[1])))
    for run_id, queries in by_run.items():
        with db.as_runner(f"r_{run_id}") as runner:
            for n, query in queries:
                rows = runner.execute(query.encode()).fetchall()
                drawn[n]["rows"] = [[_plain(x) for x in r] for r in rows]
    return drawn


def preview(note_id: str, form: Form) -> dict[str, Any]:
    """One form drawn as the page would draw it, kept nowhere: what the form shows while the
    builder picks (G11)."""
    with db.connection() as conn:
        where = place(conn, note_id, shown.load(conn, note_id), form.on)
    why = where if isinstance(where, str) else problems(form, where[2])
    drawn: dict[str, Any] = {**form.model_dump(), "ok": why is None, "why": why, "rows": []}
    if why is None and not isinstance(where, str):
        with db.as_runner(f"r_{where[0]}") as runner:
            rows = runner.execute(visual_sql(form, where[1]).encode()).fetchall()
        drawn["rows"] = [[_plain(x) for x in r] for r in rows]
    return drawn


def _plain(value: Any) -> Any:
    """A decimal is sent as written, so 3031.47 is not shown as 3031.4699999."""
    return str(value) if isinstance(value, Decimal) else value
