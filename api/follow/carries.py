# What a step carries: the columns it passes through untouched, read from its SQL. Pure.
import sqlglot
from sqlglot import exp

# {column of the step's result: (the table it is read from, its name there)}
Carried = dict[str, tuple[str, str]]


def carries(sql: str, out_columns: list[str], columns_of: dict[str, list[str]]) -> Carried:
    """Only one SELECT over tables is read. A WITH, a UNION or a subquery in FROM carries nothing,
    a computed column is never carried, and a table read only inside a condition is not a source."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except sqlglot.errors.ParseError:
        return {}
    if not isinstance(tree, exp.Select) or tree.args.get("with") or tree.args.get("with_"):
        return {}
    first = tree.args.get("from_") or tree.args.get("from")
    if first is None:
        return {}
    sources = [first.this] + [j.this for j in tree.args.get("joins") or []]
    if not all(isinstance(t, exp.Table) for t in sources):
        return {}
    alias = {t.alias_or_name: t.name for t in sources}
    found: dict[str, tuple[str, str] | None] = {}
    stars: list[str] = []
    for e in tree.expressions:
        if isinstance(e, exp.Star):
            stars += list(alias.values())
        elif isinstance(e, exp.Column) and isinstance(e.this, exp.Star):
            if e.table in alias:
                stars.append(alias[e.table])
        else:
            found[e.alias_or_name] = _bare(e, alias, columns_of)
    for table in stars:
        for column in columns_of.get(table, []):
            found.setdefault(column, (table, column))
    return {k: v for k, v in found.items() if v is not None and k in out_columns}


def _bare(
    e: exp.Expression, alias: dict[str, str], columns_of: dict[str, list[str]]
) -> tuple[str, str] | None:
    """A column with or without AS, and the one table it is read from. Anything else is computed."""
    c = e.this if isinstance(e, exp.Alias) else e
    if not isinstance(c, exp.Column) or not isinstance(c.this, exp.Identifier):
        return None
    if c.table:
        home = alias.get(c.table)
    else:  # unqualified: only when exactly one table has it
        has = [t for t in alias.values() if c.name in columns_of.get(t, [])]
        home = has[0] if len(has) == 1 else None
    return (home, c.name) if home else None
