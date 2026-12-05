# What change_note asks for, applied to a copy of the note. Pure: what is not named stays as it was.
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from api.notes.schema import Assumption, Check, Note, Output, Step

Problem = dict[str, str]


class PutStep(BaseModel):
    model_config = ConfigDict(extra="forbid")
    step: Step
    after: str = Field(
        description="for a new id: the id of the step it goes after, or an empty string for the "
        "start. Ignored for an id that exists"
    )


class Change(BaseModel):
    """The input of change_note (design/poc-contract.json, agent_tools)."""

    model_config = ConfigDict(extra="forbid")
    say: str = Field(description="one or two sentences: what changed and what was left alone")
    put_steps: list[PutStep] = Field(
        description="steps to add or replace, whole. A step you do not list stays byte for byte "
        "the same"
    )
    delete_steps: list[str] = Field(
        description="ids of steps to delete. Fix or delete what reads them in the same call"
    )
    put_outputs: list[Output]
    delete_outputs: list[str]
    put_checks: list[Check]
    delete_checks: list[str]
    put_assumptions: list[Assumption] = Field(
        description="assumptions to add. One on the same step with the same text is not repeated"
    )


def parse(args: dict[str, Any]) -> tuple[Change | None, list[Problem]]:
    try:
        return Change.model_validate(args), []
    except ValidationError as failure:
        return None, [
            {"where": ".".join(str(p) for p in e["loc"]) or "change", "problem": e["msg"]}
            for e in failure.errors()[:5]
        ]


def apply(note: Note, change: Change) -> tuple[Note, list[Problem]]:
    """The note with the change made, and what in the change named something that is not there."""
    problems = _unknown(note, change)
    steps = _put_steps([s for s in note.steps if s.id not in change.delete_steps], change.put_steps)
    gone = set(change.delete_steps) - {p.step.id for p in change.put_steps}
    outputs = _put(
        [o for o in note.outputs if o.id not in change.delete_outputs], change.put_outputs
    )
    checks = _put([c for c in note.checks if c.id not in change.delete_checks], change.put_checks)
    kept = [a for a in note.assumptions if a.step not in gone]
    added = [a for a in change.put_assumptions if a not in kept]
    changed = note.model_copy(
        update={"steps": steps, "outputs": outputs, "checks": checks, "assumptions": kept + added}
    )
    return changed, problems


def only_checks(before: Note, after: Note) -> bool:
    """True when the steps and outputs are the same and only checks or assumptions differ."""
    return before.steps == after.steps and before.outputs == after.outputs


def _unknown(note: Note, change: Change) -> list[Problem]:
    have = {
        "delete_steps": {s.id for s in note.steps},
        "delete_outputs": {o.id for o in note.outputs},
        "delete_checks": {c.id for c in note.checks},
    }
    return [
        {"where": field, "problem": f"There is no {gone} to delete."}
        for field, ids in have.items()
        for gone in getattr(change, field)
        if gone not in ids
    ]


def _put_steps(steps: list[Step], puts: list[PutStep]) -> list[Step]:
    for put in puts:
        at = next((i for i, s in enumerate(steps) if s.id == put.step.id), None)
        if at is not None:
            steps[at] = put.step
            continue
        after = next((i for i, s in enumerate(steps) if s.id == put.after), len(steps) - 1)
        steps.insert(0 if put.after == "" else after + 1, put.step)
    return steps


def _put(cards: list[Any], puts: list[Any]) -> list[Any]:
    """Replace a card with the same id in its place, or add it at the end."""
    for put in puts:
        at = next((i for i, c in enumerate(cards) if c.id == put.id), None)
        if at is None:
            cards.append(put)
        else:
            cards[at] = put
    return cards
