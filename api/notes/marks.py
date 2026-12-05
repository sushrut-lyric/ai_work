# A draft's view marked against the current one: mark, was and counts, by rule. Pure.
from typing import Any

from api.notes.diff import marks as marks_of
from api.notes.diff import parts_diff
from api.notes.schema import Note

View = dict[str, Any]


def mark(view: View, base_view: View, base: Note, note: Note) -> View:
    """Every card marked added, modified or deleted. A deleted card stays where it was."""
    found = marks_of(base, note)
    was_steps = {s["id"]: s for s in base_view["steps"]}
    was_parts = {s.id: s for s in base.steps}
    now_parts = {s.id: s for s in note.steps}
    steps = [
        _step(s, found.get(s["id"]), was_steps.get(s["id"]), was_parts, now_parts)
        for s in view["steps"]
    ]
    outputs = [_output(o, found.get(o["id"]), base_view["outputs"]) for o in view["outputs"]]
    checks = [_check(c, found.get(c["id"]), base_view["checks"]) for c in view["checks"]]
    steps = _merge(steps, base_view["steps"])
    outputs = _merge(outputs, base_view["outputs"])
    checks = _merge(checks, base_view["checks"])
    return view | {
        "steps": steps,
        "outputs": outputs,
        "checks": checks,
        "groups": _place_deleted(view["groups"], steps),
        "edges": view["edges"] + _deleted_edges(base_view["edges"], steps + outputs + checks),
        "counts": _counts(steps, outputs, checks),
    }


def _step(
    step: View, mark: str | None, was: View | None, base: dict[str, Any], now: dict[str, Any]
) -> View:
    if mark == "modified" and was is not None:
        parts = parts_diff(base[step["id"]].parts, now[step["id"]].parts)
        return step | {
            "mark": mark,
            "was": {"rows": was["run"]["rows"], "title": was["title"], "parts": parts},
        }
    if mark is None and was is not None and step["run"]["state"] == "ran":
        return step | {"was": {"rows": was["run"]["rows"]}}  # not changed, but its input was
    return step | {"mark": mark}


def _output(output: View, mark: str | None, base: list[View]) -> View:
    was = next((o for o in base if o["id"] == output["id"]), None)
    moved = was is not None and was["run"]["rows"] != output["run"]["rows"]
    return output | {"mark": mark, "was": {"rows": was["run"]["rows"]} if was and moved else None}


def _check(check: View, mark: str | None, base: list[View]) -> View:
    was = next((c for c in base if c["id"] == check["id"]), None)
    then = (was["run"]["state"], was["run"]["rows"]) if was else None
    moved = then is not None and then != (check["run"]["state"], check["run"]["rows"])
    shown = {"state": then[0], "rows": then[1]} if then and moved else None
    return check | {"mark": mark, "was": shown}


def _merge(now: list[View], base: list[View]) -> list[View]:
    """The cards of the draft, with each deleted card put back after the card it followed."""
    out = list(now)
    have = {c["id"] for c in now}
    for i, card in enumerate(base):
        if card["id"] in have:
            continue
        before = next((b["id"] for b in reversed(base[:i]) if b["id"] in have), None)
        at = 0 if before is None else next(j for j, c in enumerate(out) if c["id"] == before) + 1
        out.insert(at, card | {"mark": "deleted", "was": None})
        have.add(card["id"])
    return out


def _place_deleted(groups: list[View], steps: list[View]) -> list[View]:
    """A deleted step goes in the group of the step before it, or of the first step after it."""
    group_of = {sid: g["id"] for g in groups for sid in g["steps"]}
    order = [s["id"] for s in steps]
    for i, sid in enumerate(order):
        if sid in group_of:
            continue
        near = [o for o in reversed(order[:i]) if o in group_of] + [
            o for o in order[i + 1 :] if o in group_of
        ]
        if near:
            group_of[sid] = group_of[near[0]]
        elif groups:
            group_of[sid] = groups[0]["id"]
    return [g | {"steps": [s for s in order if group_of.get(s) == g["id"]]} for g in groups]


def _deleted_edges(base_edges: list[View], cards: list[View]) -> list[View]:
    gone = {c["id"] for c in cards if c["mark"] == "deleted"}
    return [e for e in base_edges if e["to"] in gone]


def _counts(steps: list[View], outputs: list[View], checks: list[View]) -> View:
    cards = steps + outputs + checks
    counts = {m: sum(1 for c in cards if c["mark"] == m) for m in ("added", "modified", "deleted")}
    affected = sum(1 for s in steps if s["mark"] is None and s["was"] is not None)
    return counts | {"affected": affected}
