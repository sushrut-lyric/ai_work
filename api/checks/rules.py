# A check written by rule (G12): what the builder picked in Explore, as a title and one SELECT that
# returns the rows that break it. Pure. Every value from the page reaches the SQL as a literal.
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from psycopg import sql
from pydantic import BaseModel

from api.errors import AppError
from api.tables import lens as lenses
from api.tables.lens import NUMBER_TYPES
from api.visuals.query import VALUES, Form

Kind = Literal["filled", "unique", "between", "one_of", "visual", "no_match"]
Op = Literal["least", "most", "exactly"]
BREAKS = {"least": "<", "most": ">", "exactly": "<>"}  # a value breaks "at least" when it is below
OP_WORD = {"least": "at least", "most": "at most", "exactly": "exactly"}
AGG_WORD = {"count": "rows", "sum": "total", "avg": "average", "min": "smallest", "max": "largest"}


class Rule(BaseModel):
    """What the page sends: a kind, and only the parts that kind reads."""

    kind: Kind
    column: str | None = None
    low: str | None = None
    high: str | None = None
    values: list[str] = []
    form: Form | None = None  # a KPI or a bar
    op: Op | None = None
    value: str | None = None
    filter: lenses.Filter | None = None


def written(rule: Rule, table: str, columns: list[dict[str, Any]]) -> tuple[str, str]:
    """The title and the SQL of the check on `table`, whose columns are `columns`."""
    types = {c["name"]: c["type"] for c in columns}
    t = sql.Identifier(table)
    if rule.kind == "visual":
        return _visual(rule, t, types)
    if rule.kind == "no_match":
        if rule.filter is None or not rule.filter.rules:
            raise AppError("bad_check", "Add a filter first: the check is that no row matches it.")
        where = _where(rule.filter, types)
        return f"No row where {_filter_words(rule.filter)}", _text(
            "select * from {} where {}", t, where
        )
    col = _column(rule.column, types)
    name = rule.column or ""
    if rule.kind == "filled":
        return f"Every row has {name}", _text("select * from {} where {} is null", t, col)
    if rule.kind == "unique":
        q = "select {c}, count(*) as rows from {t} group by {c} having count(*) > 1"
        return f"Each {name} is on one row", sql.SQL(q).format(c=col, t=t).as_string(None)
    if rule.kind == "between":
        if types[name] not in NUMBER_TYPES:
            raise AppError("bad_check", f'"{name}" holds text, so it has no smallest or largest.')
        low, high = _number(rule.low), _number(rule.high)
        q = "select * from {} where {} < {} or {} > {}"
        found = sql.SQL(q).format(t, col, sql.Literal(low), col, sql.Literal(high))
        return f"{name} stays between {low} and {high}", found.as_string(None)
    if not rule.values:
        raise AppError("bad_check", "Pick at least one value.")
    allowed = sql.SQL(", ").join(sql.Literal(v) for v in rule.values)
    q = "select * from {} where {} is null or {}::text not in ({})"
    shown = ", ".join(rule.values)
    return f"{name} is one of {shown}", sql.SQL(q).format(t, col, col, allowed).as_string(None)


def _visual(rule: Rule, t: sql.Identifier, types: dict[str, str]) -> tuple[str, str]:
    """A KPI must hold as a whole; a bar must hold for every value of its `by`."""
    form, op = rule.form, rule.op
    if form is None or op is None or form.kind == "pivot":
        raise AppError("bad_check", "Only a KPI or a bar can become a check. Ask the agent.")
    if form.agg not in VALUES:
        raise AppError("bad_check", f'"{form.agg}" is not a value a visual shows.')
    measure = _column(form.measure, types) if form.agg != "count" else None
    agg = sql.SQL(VALUES[form.agg]).format(m=measure) if measure else sql.SQL("count(*)")
    n = sql.Literal(_number(rule.value))
    what = f"{AGG_WORD[form.agg]}{' ' + (form.measure or '') if measure else ''}"
    expect = f"{OP_WORD[op]} {_number(rule.value)}"
    breaks = sql.SQL(BREAKS[op])
    counted = form.agg == "count"
    if form.kind == "kpi":
        q = sql.SQL("select {a} as value from {t} having {a} {b} {n}")
        title = f"The table has {expect} rows" if counted else f"The {what} is {expect}"
        return title, q.format(a=agg, t=t, b=breaks, n=n).as_string(None)
    by = _column(form.by, types)
    q = sql.SQL("select {by}, {a} as value from {t} group by {by} having {a} {b} {n}")
    found = q.format(by=by, a=agg, t=t, b=breaks, n=n).as_string(None)
    each = f"{expect} rows" if counted else f"its {what} {expect}"
    return f"Every {form.by} has {each}", found


def _column(name: str | None, types: dict[str, str]) -> sql.Identifier:
    if not name or name not in types:
        raise AppError("bad_check", f'There is no column "{name}" in this table.')
    return sql.Identifier(name)


def _number(value: str | None) -> Decimal:
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise AppError("bad_check", f'"{value}" is not a number.') from None


def _where(f: lenses.Filter, types: dict[str, str]) -> sql.Composed:
    """The filter of the Data tab as literals, as `lens.where_of` writes it with parameters."""
    parts = []
    for r in f.rules:
        col = _column(r.column, types)
        numeric = types[r.column] in NUMBER_TYPES
        number = numeric and (r.op in ("gt", "lt") or (r.op in ("is", "not") and _is(r.value)))
        value: sql.Composable = sql.Literal(_number(r.value) if number else r.value)
        cast = sql.SQL("{}") if number else sql.SQL("{}::text")
        if r.op == "blank":
            parts.append(sql.SQL("{} is null").format(col))
        elif r.op == "has":
            like = sql.Literal(f"%{lenses.like_escape(r.value)}%")
            parts.append(sql.SQL("{}::text ilike {}").format(col, like))
        else:
            sign = {"is": "=", "not": "is distinct from", "gt": ">", "lt": "<"}[r.op]
            parts.append(sql.SQL("{} {} {}").format(cast.format(col), sql.SQL(sign), value))
    return sql.SQL("({})").format(sql.SQL(" or " if f.any else " and ").join(parts))


def _is(value: str) -> bool:
    try:
        Decimal(value)
    except InvalidOperation:
        return False
    return True


def _filter_words(f: lenses.Filter) -> str:
    words = {
        "is": "is",
        "not": "is not",
        "has": "contains",
        "gt": "is more than",
        "lt": "is less than",
    }
    said = [
        f"{r.column} is empty" if r.op == "blank" else f"{r.column} {words[r.op]} {r.value}"
        for r in f.rules
    ]
    return (" or " if f.any else " and ").join(said)


def _text(template: str, *parts: sql.Composable) -> str:
    return sql.SQL(template).format(*parts).as_string(None)
