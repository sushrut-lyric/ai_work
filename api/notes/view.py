# The one document the page draws, worked out by rule from the note, its run and the tables. Pure.
from typing import Any

from api.notes import marks
from api.notes.schema import Note
from api.tables.schema import Table

View = dict[str, Any]
STEP_RUN = ("state", "rows", "ms", "columns", "hash")
CHECK_RUN = ("state", "rows", "ms", "hash")


def build_view(
    note: Note,
    run: dict[str, Any],
    tables: list[Table],
    status: str = "current",
    base: tuple[Note, dict[str, Any]] | None = None,  # a draft is marked against (note, run)
    compared: dict[str, Any] | None = None,  # as stored on the run: {with, against, outputs}
) -> View:
    """`run` is {"steps": {id: {...}}, "checks": {id: {...}}} as written by the runner."""
    by_table = {t.table: t.id for t in tables} | {s.table: s.id for s in note.steps}
    step_runs, check_runs = run.get("steps", {}), run.get("checks", {})
    rows_of: dict[str, int | None] = {t.id: t.rows for t in tables}
    rows_of.update({sid: r.get("rows") for sid, r in step_runs.items()})
    cols_of: dict[str, list[dict[str, str]]] = {
        t.id: [{"name": c.name, "type": c.type} for c in t.columns] for t in tables
    }
    cols_of.update({sid: r.get("columns") or [] for sid, r in step_runs.items()})

    steps = [_step(s.model_dump(), step_runs.get(s.id, {}), by_table, rows_of) for s in note.steps]
    reads_of = {s["id"]: s["reads"] for s in steps}
    outputs = [_output(o.model_dump(), rows_of, cols_of, reads_of) for o in note.outputs]
    if compared:
        found = compared.get("outputs", {})
        for o in outputs:
            if o["id"] in found:
                o["compare"] = {"with": compared["with"], **found[o["id"]]}
    checks = [_check(c.model_dump(), check_runs.get(c.id, {}), by_table) for c in note.checks]
    for c in checks:
        c["at"] = _beside(c["on"], steps, outputs)
    view = {
        "title": note.title,
        "status": status,
        "inputs": [
            _input(t, [x["id"] for x in [*steps, *checks] if t.id in x["reads"]]) for t in tables
        ],
        "steps": steps,
        "outputs": outputs,
        "checks": checks,
        "groups": _groups(outputs, steps, checks),
        "edges": _edges(steps, outputs, checks),
        "assumptions": [a.model_dump() for a in note.assumptions],
        "counts": None,
    }
    if base is None:
        return view
    return marks.mark(view, build_view(base[0], base[1], tables), base[0], note)


def _input(table: Table, read_by: list[str]) -> View:
    """`read_by`: the steps and checks that read it, which is why its cross is off (G5). A table
    only a check reads is used: deleting it would break the check."""
    view = table.model_dump(exclude={"table"}) | {"table": table.table}
    return view | {"used": bool(read_by), "read_by": read_by}


def _step(step: View, ran: View, by_table: dict[str, str], rows_of: dict[str, int | None]) -> View:
    reads = [by_table[n] for n in ran.get("reads", []) if n in by_table]
    rows = ran.get("rows")
    first = rows_of.get(reads[0]) if reads else None
    removed = (
        max(0, first - rows)
        if step["tag"] == "filter" and first is not None and rows is not None
        else 0
    )
    run = {k: ran.get(k) for k in STEP_RUN}
    run["state"] = ran.get("state", "planned")
    run["columns"] = ran.get("columns") or []
    return step | {"reads": reads, "run": run, "removed": removed, "mark": None, "was": None}


def _output(
    output: View,
    rows_of: dict[str, int | None],
    cols_of: dict[str, list[dict[str, str]]],
    reads_of: dict[str, list[str]],
) -> View:
    cols = [
        c | {"first_seen": _first_seen(c["name"], output["step"], cols_of, reads_of)}
        for c in cols_of.get(output["step"], [])
    ]
    have = {c["name"] for c in cols}
    return output | {
        "columns": cols,
        "missing": [a for a in output["asked_columns"] if a not in have] if cols else [],
        "run": {"rows": rows_of.get(output["step"])},
        "mark": None,
        "was": None,
        "compare": None,
    }


def _first_seen(
    column: str,
    at: str,
    cols_of: dict[str, list[dict[str, str]]],
    reads_of: dict[str, list[str]],
) -> str:
    """Walk back while a table the card reads has the column. Where it stops is where it appears."""
    while True:
        back = next(
            (
                p
                for p in reads_of.get(at, [])
                if any(c["name"] == column for c in cols_of.get(p, []))
            ),
            None,
        )
        if back is None:
            return at
        at = back


def _check(check: View, ran: View, by_table: dict[str, str]) -> View:
    run = {k: ran.get(k) for k in CHECK_RUN}
    run["state"] = ran.get("state", "planned")
    reads = [by_table[n] for n in ran.get("reads", []) if n in by_table]
    return check | {"reads": reads, "run": run, "mark": None, "was": None}


def _beside(on: str, steps: list[View], outputs: list[View]) -> str | None:
    """The step a check is drawn beside: its own, its output's, or for a table the first step
    that reads it (G12). None when no step reads the table."""
    if on.startswith("t_"):
        return next((s["id"] for s in steps if on in s["reads"]), None)
    return next((o["step"] for o in outputs if o["id"] == on), on)


def _upstream(step_id: str, reads_of: dict[str, list[str]]) -> set[str]:
    seen: set[str] = set()
    todo = list(reads_of.get(step_id, []))
    while todo:
        at = todo.pop()
        if at not in seen:
            seen.add(at)
            todo.extend(reads_of.get(at, []))
    return seen


def _groups(outputs: list[View], steps: list[View], checks: list[View]) -> list[View]:
    """One group for each output. A step goes to the first output that needs it. The steps no
    output needs go in a last group, which a note with checks and no output has alone (G8)."""
    reads_of = {s["id"]: s["reads"] for s in steps}
    groups: list[View] = []
    taken: set[str] = set()
    for i, output in enumerate(outputs, start=1):
        need = _upstream(output["step"], reads_of) | {output["step"]}
        mine = [s["id"] for s in steps if s["id"] in need and s["id"] not in taken]
        taken |= set(mine)
        groups.append(_group(f"g{i}", output["group"], mine, outputs, checks, reads_of))
    loose = [s["id"] for s in steps if s["id"] not in taken]
    if loose:
        groups.append(_group("g0", "Not used by an output", loose, [], checks, reads_of))
    return groups


def _group(
    gid: str,
    name: str,
    mine: list[str],
    outputs: list[View],
    checks: list[View],
    reads_of: dict[str, list[str]],
) -> View:
    """Its inputs are the tables its steps read, and those its checks read, so every card a
    group draws has its table beside it."""
    reads = [p for sid in mine for p in reads_of[sid]]
    reads += [p for c in checks if c.get("at") in mine for p in c["reads"]]
    return {
        "id": gid,
        "name": name,
        "steps": mine,
        "inputs": list(dict.fromkeys(p for p in reads if p.startswith("t_"))),
        "refs": list(dict.fromkeys(p for p in reads if not p.startswith("t_") and p not in mine)),
        "outputs": [o["id"] for o in outputs if o["step"] in mine],
    }


def _edges(steps: list[View], outputs: list[View], checks: list[View]) -> list[View]:
    return (
        [{"from": p, "to": s["id"]} for s in steps for p in s["reads"]]
        + [{"from": o["step"], "to": o["id"]} for o in outputs]
        + [{"from": c["on"], "to": c["id"]} for c in checks]
    )
