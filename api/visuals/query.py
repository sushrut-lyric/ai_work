# A visual's small form to one query, by rule (poc-contract visual_rule). Pure: no database.
import re
from typing import Any

from pydantic import BaseModel

KINDS = ("kpi", "bar", "pivot")
VALUES = {
    "count": "count(*)",
    "sum": "sum({m})",
    "avg": "round(avg({m}), 2)",
    "min": "min({m})",
    "max": "max({m})",
}
NUMBER_TYPES = ("integer", "decimal")
BAR_VALUES = 20  # a bar shows at most this many values
NAME = re.compile(r"^[a-z_][a-z0-9_]*$")  # the names the tables and steps are given


class Form(BaseModel):
    """What the builder or the agent picks. measure, by and across are empty when not used."""

    on: str
    title: str
    kind: str
    agg: str
    measure: str | None = None
    by: str | None = None
    across: str | None = None


def tidy(form: Form) -> Form:
    """Empty strings, as the agent's strict schema sends them, become None. Unused parts go."""
    measure = (form.measure or None) if form.agg != "count" else None
    by = (form.by or None) if form.kind != "kpi" else None
    across = (form.across or None) if form.kind == "pivot" else None
    return form.model_copy(update={"measure": measure, "by": by, "across": across})


def problems(form: Form, columns: list[dict[str, Any]]) -> str | None:
    """Why the form cannot be drawn on a table with these columns, or None. Nothing typed by a
    person or a model reaches the SQL: each name must be a column of the table."""
    types = {c["name"]: c["type"] for c in columns}
    if form.kind not in KINDS:
        return f'"{form.kind}" is not a kind of visual. Use a KPI, a bar or a pivot.'
    if form.agg not in VALUES:
        return (
            f'"{form.agg}" is not something to show. Use rows, total, average, smallest or largest.'
        )
    if form.agg != "count":
        if not form.measure:
            return "Pick the number column to add up."
        if types.get(form.measure) not in NUMBER_TYPES:
            return f'"{form.measure}" is not a number column of this table.'
    for part in (form.by, form.across):
        if part is not None and part not in types:
            return f'"{part}" is not a column of this table.'
    if form.kind != "kpi" and not form.by:
        return "Pick the column to show it by."
    if form.kind == "pivot" and (not form.across or form.across == form.by):
        return "Pick a second column, different from the first, for a pivot."
    return None


def visual_sql(form: Form, table: str) -> str:
    """The one query for a form that `problems` passed. Written exactly as the contract gives it."""
    named = [n for n in (table, form.measure, form.by, form.across) if n]
    if not all(NAME.match(n) for n in named):  # a guard behind the guard: no quoting is needed
        raise ValueError(f"Not a plain name in {named}")
    value = VALUES[form.agg].format(m=form.measure)
    if form.kind == "kpi":
        return f"SELECT {value} AS value FROM {table}"
    if form.kind == "bar":
        return (
            f"SELECT {form.by}::text AS label, {value} AS value FROM {table} "
            f"GROUP BY 1 ORDER BY 2 DESC NULLS LAST, 1 LIMIT {BAR_VALUES}"
        )
    return (
        f"SELECT {form.by}::text AS r, {form.across}::text AS c, {value} AS value FROM {table} "
        "GROUP BY 1, 2 ORDER BY 1, 2"
    )
