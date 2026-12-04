# One query for an output: its steps in order as CTEs, the plain lines kept as comments. Pure.
from api.notes.schema import Note, Step


def _needed(note: Note, step_id: str, reads: dict[str, list[str]]) -> list[Step]:
    """The step named and every step it reads, directly or not, in the order of the note."""
    need: set[str] = set()
    todo = [step_id]
    while todo:
        at = todo.pop()
        if at not in need:
            need.add(at)
            todo += reads.get(at, [])
    return [s for s in note.steps if s.id in need]


def _body(step: Step) -> str:
    return "\n".join((f"-- {p.line}\n" if p.line else "") + p.sql for p in step.parts)


def _indent(text: str) -> str:
    return "\n".join("  " + line for line in text.split("\n"))


def query_of(note: Note, output_id: str, reads: dict[str, list[str]]) -> dict[str, object]:
    """`{"steps": how many, "text": the query}`. `reads` is the ids each step reads, by parse."""
    output = next(o for o in note.outputs if o.id == output_id)
    steps = _needed(note, output.step, reads)
    ctes = [f"{s.table} AS (\n{_indent(_body(s))}\n)" for s in steps[:-1]]
    head = "WITH " + ",\n".join(ctes) + "\n" if ctes else ""
    return {"steps": len(steps), "text": head + _body(steps[-1])}
