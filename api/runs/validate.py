# What a note may contain before anything runs. Pure: parses SQL with sqlglot, touches no database.
import re
from typing import Any

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from api import settings
from api.notes.schema import Note, step_sql

Problem = dict[str, str]
NAME = re.compile(r"^[a-z][a-z0-9_]*$")
DENIED_PREFIXES = ("pg_", "lo_")
DENIED_NAMES = ("set_config", "current_setting", "dblink", "query_to_xml")
WRITERS = (exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Alter, exp.Command)


def reads_of(sql: str, known: set[str] | list[str]) -> list[str]:
    """The known tables a query names, in the order it names them, not counting its own CTEs."""
    tree = sqlglot.parse_one(sql, read="postgres")
    own = {c.alias for c in tree.find_all(exp.CTE)}
    found = {t.name for t in tree.find_all(exp.Table)} & set(known) - own
    return sorted(found, key=lambda n: re.search(rf"\b{re.escape(n)}\b", sql).start())  # type: ignore[union-attr]


def planned(note: Note, tables: list[str]) -> dict[str, Any]:
    """A run of a plan that has not run: every card planned, its reads read from the SQL.

    The page draws a plan's lines from it, as it draws a built note's from the runner's record.
    """
    known = set(tables) | {s.table for s in note.steps}
    steps = {
        s.id: {"state": "planned", "reads": reads_of(step_sql(s), known - {s.table})}
        for s in note.steps
    }
    checks = {
        c.id: {"state": "planned", "reads": reads_of(c.sql.strip().rstrip(";"), known)}
        for c in note.checks
    }
    return {"steps": steps, "checks": checks}


def sql_problem(sql: str, allowed: set[str]) -> str | None:
    """Why this text may not run as a step, a check or a query. None when it may."""
    try:
        trees = [t for t in sqlglot.parse(sql, read="postgres") if t is not None]
    except SqlglotError as error:
        return f"This is not SQL that Postgres reads: {str(error).splitlines()[0]}"
    if len(trees) != 1:
        return "It must be exactly one statement."
    tree = trees[0]
    if not isinstance(tree, exp.Select | exp.SetOperation):
        return "It must be one SELECT."
    if tree.args.get("into") or tree.args.get("locks") or any(tree.find_all(*WRITERS)):
        return "It must only read. INTO, FOR UPDATE and statements that write are not allowed."
    return _names_problem(tree, allowed)


def _names_problem(tree: exp.Expression, allowed: set[str]) -> str | None:
    own = {c.alias for c in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        if not table.name:
            continue  # a function used as a table: the function list below covers it
        if table.db or table.catalog:
            return f"{table.db}.{table.name} has a schema in front. Name a table without one."
        if table.name not in allowed and table.name not in own:
            return f"{table.name} is not an input or an earlier step."
    for func in tree.find_all(exp.Func):
        name = (func.name if isinstance(func, exp.Anonymous) else func.sql_name()).lower()
        if name.startswith(DENIED_PREFIXES) or name in DENIED_NAMES:
            return f"The function {name} is not allowed."
    return None


def problems(note: Note, table_names: list[str]) -> list[Problem]:
    """Everything wrong with a note, as {where, problem}. Empty means it may run."""
    found: list[Problem] = []

    def add(where: str, problem: str) -> None:
        found.append({"where": where, "problem": problem})

    _shape_problems(note, set(table_names), add)
    inputs = set(table_names)
    earlier: set[str] = set()
    for step in note.steps:
        problem = sql_problem(step_sql(step), inputs | earlier)
        if problem:
            add(step.id, problem)
        earlier.add(step.table)
    everything = inputs | {s.table for s in note.steps}
    for check in note.checks:
        problem = sql_problem(check.sql.strip().rstrip(";"), everything)
        if problem:
            add(check.id, problem)
    return found


def _shape_problems(note: Note, inputs: set[str], add: Any) -> None:
    if not note.steps:
        add("note", "A note needs at least one step.")
    if not note.outputs and not note.checks:  # a note that only verifies has checks alone (G8)
        add("note", "A note needs at least one output or one check.")
    if len(note.steps) > settings.MAX_STEPS:
        add(
            "note",
            f"A note has at most {settings.MAX_STEPS} steps. This one has {len(note.steps)}.",
        )
    if len(note.checks) > settings.MAX_CHECKS:
        add(
            "note",
            f"A note has at most {settings.MAX_CHECKS} checks. This one has {len(note.checks)}.",
        )
    for kind, items in (("step", note.steps), ("output", note.outputs), ("check", note.checks)):
        ids = [i.id for i in items]
        for repeated in sorted({i for i in ids if ids.count(i) > 1}):
            add(repeated, f"The id {repeated} is used by more than one {kind}.")
    tables = [s.table for s in note.steps]
    for step in note.steps:
        if not NAME.match(step.table):
            add(step.id, f"The table name {step.table} must be lower snake case.")
        elif tables.count(step.table) > 1:
            add(step.id, f"The table name {step.table} is used by more than one step.")
        elif step.table in inputs:
            add(step.id, f"The table name {step.table} is already the name of an input.")
        if not step.parts or not step_sql(step):
            add(step.id, "The step has no SQL.")
    step_ids = {s.id for s in note.steps}
    output_ids = {o.id for o in note.outputs}
    for output in note.outputs:
        if output.step not in step_ids:
            add(output.id, f"The output saves {output.step}, which is not a step.")
    table_ids = {f"t_{name}" for name in inputs}  # a check from Explore may sit on a table (G12)
    for check in note.checks:
        if check.on not in step_ids | output_ids | table_ids:
            add(check.id, f"The check is on {check.on}, which is not a step, an output or a table.")
    for assumption in note.assumptions:
        if assumption.step not in step_ids:
            add("assumptions", f"An assumption names {assumption.step}, which is not a step.")
