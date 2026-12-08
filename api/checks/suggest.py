# The checks that fit one column of a card, filled from its profile: what "+ Check" offers (G12).
from typing import Any

from api import settings
from api.checks.rules import Rule, written
from api.runs import profiles
from api.tables.lens import NUMBER_TYPES


def suggest(note_id: str, on: str, column: str) -> list[dict[str, Any]]:
    """Every row has it, each value once, between its smallest and largest, one of its few values.
    Each with its title. Nothing runs: the page tries one before Add."""
    profile = profiles.of_element(note_id, on)
    found = next((c for c in profile if c["name"] == column), None)
    if found is None:
        return []
    cols = [{"name": c["name"], "type": c["type"]} for c in profile]
    rules = [Rule(kind="filled", column=column), Rule(kind="unique", column=column)]
    if found["type"] in NUMBER_TYPES and found["min"] is not None and found["max"] is not None:
        rules.append(
            Rule(kind="between", column=column, low=str(found["min"]), high=str(found["max"]))
        )
    top = [str(v) for v, _ in found.get("top") or [] if v is not None]
    if 0 < found["distinct"] <= settings.ONE_OF_MOST and len(top) == found["distinct"]:
        rules.append(Rule(kind="one_of", column=column, values=top))
    return [
        {"rule": r.model_dump(exclude_none=True), "title": written(r, on, cols)[0]} for r in rules
    ]
