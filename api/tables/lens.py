# The lens on a table under the page: a filter and a sort, written as SQL by rule. Pure.
# Every column is checked against the table and every value is a parameter: no typed text is SQL.
import json
from typing import Any, Literal

from psycopg import sql
from pydantic import BaseModel, Field, ValidationError

from api import settings
from api.errors import AppError

NUMBER_TYPES = ("integer", "decimal")
BAD = "That filter or sort cannot be read."
Op = Literal["is", "not", "has", "gt", "lt", "blank"]


class Rule(BaseModel):
    column: str
    op: Op
    value: str = ""


class Filter(BaseModel):
    any: bool = False  # false: every rule holds. true: one is enough
    rules: list[Rule] = Field(default_factory=list, max_length=settings.LENS_RULES)


class Sort(BaseModel):
    column: str
    dir: Literal["asc", "desc"] = "asc"


class Lens(BaseModel):
    sort: list[Sort] = Field(default_factory=list, max_length=settings.LENS_SORTS)
    filter: Filter = Field(default_factory=Filter)


def from_query(sort: str | None, filter: str | None, any: bool) -> Lens:
    """From the rows call: sort=cost_usd:desc,carrier and filter=[{"column", "op", "value"}]."""
    try:
        sorts = [_sort(s) for s in (sort or "").split(",") if s.strip()]
        rules = json.loads(filter) if filter else []
        return Lens(sort=sorts, filter=Filter(any=any, rules=rules))
    except (ValueError, ValidationError):
        raise AppError("invalid_lens", BAD) from None


def _sort(word: str) -> Sort:
    column, _, way = word.strip().partition(":")
    return Sort.model_validate({"column": column, "dir": way or "asc"})


def where_of(
    f: Filter, columns: list[dict[str, Any]], alias: str | None = None
) -> tuple[sql.Composed, list[str]]:
    """The WHERE of a filter, and its parameters. No rules: true."""
    types = {c["name"]: c["type"] for c in columns}
    parts, params = [], []
    for r in f.rules:
        if r.column not in types:
            raise AppError("invalid_lens", f'There is no column "{r.column}" in this table.')
        number = types[r.column] in NUMBER_TYPES
        if r.op in ("gt", "lt") and not number:
            raise AppError("invalid_lens", f'"{r.column}" holds text, so it has no more or less.')
        if r.op in ("gt", "lt") and not _is_number(r.value):
            raise AppError("invalid_lens", f'"{r.value}" is not a number.')
        col = sql.Identifier(alias, r.column) if alias else sql.Identifier(r.column)
        part, value = _rule(r, col, number and _is_number(r.value))
        parts.append(part)
        params += value
    if not parts:
        return sql.Composed([sql.SQL("true")]), []
    joint = sql.SQL(" or " if f.any else " and ")
    return sql.SQL("({})").format(joint.join(parts)), params


def _is_number(value: str) -> bool:
    try:
        float(value)
    except ValueError:
        return False
    return True


def _rule(r: Rule, col: sql.Identifier, number: bool) -> tuple[sql.Composable, list[str]]:
    """A number column is compared as a number when the value is one, so 2128.8 finds 2128.80."""
    if r.op == "blank":
        return sql.SQL("{} is null").format(col), []
    if number and r.op in ("is", "not"):
        sign = sql.SQL("=" if r.op == "is" else "is distinct from")
        return sql.SQL("{} {} %s::numeric").format(col, sign), [r.value]
    if r.op == "is":
        return sql.SQL("{}::text = %s").format(col), [r.value]
    if r.op == "not":
        return sql.SQL("{}::text is distinct from %s").format(col), [r.value]
    if r.op == "has":
        return sql.SQL("{}::text ilike %s").format(col), [f"%{like_escape(r.value)}%"]
    sign = sql.SQL(">" if r.op == "gt" else "<")
    return sql.SQL("{} {} %s::numeric").format(col, sign), [r.value]


def like_escape(value: str) -> str:
    """contains: the value is matched as typed, so % and _ are not wildcards."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def order_of(sorts: list[Sort], columns: list[dict[str, Any]]) -> sql.Composable:
    """The ORDER BY, empty when nothing is sorted. Empty values go last either way."""
    names = {c["name"] for c in columns}
    for s in sorts:
        if s.column not in names:
            raise AppError("invalid_lens", f'There is no column "{s.column}" in this table.')
    if not sorts:
        return sql.SQL("")
    keys = [
        sql.SQL("{} {} nulls last").format(sql.Identifier(s.column), sql.SQL(s.dir)) for s in sorts
    ]
    return sql.SQL(" order by {}").format(sql.SQL(", ").join(keys))


def is_on(lens: Lens) -> bool:
    return bool(lens.sort or lens.filter.rules)


def select_of(
    relation: sql.Composable,
    columns: list[dict[str, Any]],
    lens: Lens,
    limit: int | None,
    shown: list[str] | None = None,
) -> tuple[sql.Composed, list[str]]:
    """The rows that pass, in the sorted order, every value as text. `shown` picks the columns
    of a download, in its order; the rows call sends them all, for the page hides its own."""
    names = [c["name"] for c in columns]
    picked = shown or names
    if not set(picked) <= set(names):
        raise AppError("invalid_lens", "One of those columns is not in this table.")
    where, params = where_of(lens.filter, columns)
    select = sql.SQL(", ").join(sql.SQL("{}::text").format(sql.Identifier(n)) for n in picked)
    cut = sql.SQL(" limit {}").format(sql.Literal(limit)) if limit is not None else sql.SQL("")
    query = sql.SQL("select {} from {} where {}{}{}").format(
        select, relation, where, order_of(lens.sort, columns), cut
    )
    return query, params


def count_of(
    relation: sql.Composable, columns: list[dict[str, Any]], f: Filter
) -> tuple[sql.Composed, list[str]]:
    """How many rows pass the filter: over every row, not the first 100."""
    where, params = where_of(f, columns)
    return sql.SQL("select count(*) from {} where {}").format(relation, where), params
