# What moved since the last run, read from the note's view marked against it. Pure.
from typing import Any

View = dict[str, Any]


def moved(view: View) -> list[View]:
    """Checks whose result moved, outputs whose rows differ, steps whose rows moved.

    A check that fails now comes first, with a warning. The page words each line.
    """
    checks = [
        {
            "id": c["id"],
            "kind": "check",
            "title": c["title"],
            "warn": c["run"]["state"] == "failed",
            "now": {"state": c["run"]["state"], "rows": c["run"]["rows"]},
            "was": c["was"],
        }
        for c in view["checks"]
        if c.get("was")
    ]
    outputs = [
        {
            "id": o["id"],
            "kind": "output",
            "title": o["name"],
            "warn": False,
            "compare": o["compare"],
        }
        for o in view["outputs"]
        if o.get("compare") and not o["compare"]["same"]
    ]
    steps = [
        {
            "id": s["id"],
            "kind": "step",
            "title": s["title"],
            "warn": False,
            "now": {"rows": s["run"]["rows"]},
            "was": {"rows": s["was"]["rows"]},
        }
        for s in view["steps"]
        if s.get("was") and s["was"]["rows"] != s["run"]["rows"]
    ]
    lines = checks + outputs + steps
    return [x for x in lines if x["warn"]] + [x for x in lines if not x["warn"]]
