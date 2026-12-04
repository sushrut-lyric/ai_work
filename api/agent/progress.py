# The line the page shows while an ask works. Written by the server from rows, never by the model.
from typing import Any


def status_line(events: list[dict[str, Any]], steps: dict[str, dict[str, Any]]) -> str:
    """`steps` is the state of the run being built, or empty when no run has started."""
    if steps:
        done = sum(1 for s in steps.values() if s["state"] in ("ran", "reused"))
        if done < len(steps):
            return f"Running step {done + 1} of {len(steps)}"
        return "Checking the result"
    saves = [e for e in events if e.get("kind") == "tool" and e.get("name") == "save_note"]
    if saves:
        return "Repairing the note"
    return "Reading the tables" if len(events) < 4 else "Writing the note"
