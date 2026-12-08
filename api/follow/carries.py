# What a step carries: the columns it passes through untouched, read from its SQL. Pure.
import sqlglot
from sqlglot import exp

# {column of the step's result: (the table it is read from, its name there)}
Carried = dict[str, tuple[str, str]]
# {a table a check reads: {its column: the column of the check it matches}}
Keys = dict[str, dict[str, str]]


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


def check_keys(sql: str, out_columns: list[str], columns_of: dict[str, list[str]]) -> Keys:
    """A check's rows tie back to what it reads two ways: a column it selects bare (a GROUP BY key
    too), and inside EXISTS or NOT EXISTS, a column of the inner table set equal to a carried one.
    So "carriers with no rate at their port" ties to the rates by carrier and port. Pure."""
    keys: Keys = {}
    carried = carries(sql, out_columns, columns_of)
    for out, (table, src) in carried.items():
        keys.setdefault(table, {})[src] = out
    tree = sqlglot.parse_one(sql, read="postgres") if carried else None
    first = tree.args.get("from_") or tree.args.get("from") if tree else None
    if tree is None or first is None:
        return keys
    outer = {
        t.alias_or_name: t.name
        for t in [first.this] + [j.this for j in tree.args.get("joins") or []]
    }
    back = {pair: out for out, pair in carried.items()}
    for inside in tree.find_all(exp.Exists):
        inner = _inner_table(inside.this)
        where = inside.this.args.get("where") if inner else None
        if inner is None or where is None:
            continue
        for eq in where.find_all(exp.EQ):
            for a, b in ((eq.left, eq.right), (eq.right, eq.left)):
                if not (isinstance(a, exp.Column) and isinstance(b, exp.Column)):
                    continue
                theirs = back.get((outer.get(b.table, ""), b.name))
                if a.table == inner.alias_or_name and theirs:
                    keys.setdefault(inner.name, {})[a.name] = theirs
    return keys


def _inner_table(q: exp.Expression) -> exp.Table | None:
    """The one table a subquery reads from, or None when it reads more or something else."""
    first = q.args.get("from_") or q.args.get("from") if isinstance(q, exp.Select) else None
    if first is None or q.args.get("joins") or not isinstance(first.this, exp.Table):
        return None
    return first.this
