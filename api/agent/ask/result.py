# The result block, written from what save_note or change_note did, never from the model. Pure.
from typing import Any

Result = dict[str, Any]


def result_of(
    saves: list[dict[str, Any]],
    stopped: str | None,
    owns: list[dict[str, Any]] | None = None,
    visuals: list[dict[str, Any]] | None = None,
) -> Result:
    """`saves` is what each save_note call gave back. `stopped` is why the ask ended early.
    `owns` is what compare_with_query found, `visuals` what save_visuals added."""
    made = _made(saves, stopped)
    if owns and made["changed"]:
        made["own"] = owns[-1]
    if visuals:
        made["visuals"] = visuals
    return made


def _made(saves: list[dict[str, Any]], stopped: str | None) -> Result:
    good = [s for s in saves if s["ok"]]
    if good:
        last = good[-1]
        return {
            "changed": True,
            "draft": last.get("draft", False),
            "plan": last.get("plan", False),  # kept as a plan: nothing ran
            "version": last["version"],
            "steps": [
                {"id": s["id"], "state": s["state"], "rows": s["rows"]} for s in last["steps"]
            ],
            "outputs": last["outputs"],
            "checks_failed": [c["id"] for c in last["checks"] if c["state"] != "passed"],
            "checks": _checks(last),
            "assumptions": last["assumptions"],
            "diff": last["diff"],
            "reran": _reran(last),
        }
    return {"changed": False, "reason": stopped or _why_not(saves)}


def _checks(save: dict[str, Any]) -> dict[str, Any]:
    """How many checks, which have rows that break them, which could not run."""
    got = save["checks"]
    title = {t["id"]: t["title"] for t in save["check_titles"]}
    return {
        "n": len(got),
        "failed": [
            {"id": c["id"], "title": title[c["id"]], "rows": c["rows"]}
            for c in got
            if c["state"] == "failed"
        ],
        "errored": [
            {"id": c["id"], "title": title[c["id"]], "error": c["error"]}
            for c in got
            if c["state"] == "error"
        ],
    }


def _reran(save: dict[str, Any]) -> int:
    """Steps that ran again though the change did not touch them: they read one that it did."""
    moved = save["diff"] or {"added": [], "modified": []}
    touched = {c["id"] for c in moved["added"] + moved["modified"]}
    return sum(1 for s in save["steps"] if s["state"] == "ran" and s["id"] not in touched)


def _why_not(saves: list[dict[str, Any]]) -> str:
    if not saves:
        return "The note is as it was."
    last = saves[-1]
    if last["problems"]:
        found = last["problems"][0]
        return f"The note was not kept. {found['where']}: {found['problem']}"
    failed = next((s for s in last["steps"] if s["state"] == "failed"), None)
    if failed:
        return f"The note was not kept. Step {failed['id']} failed: {failed['error']}"
    return "No note was saved."


def one_line(reply: str | None, result: Result | None) -> str:
    """What an earlier ask did, in a line, for the model's reminder of the chat."""
    if result and result.get("kind") == "ran":  # the builder pressed Run: no model was asked
        if not result.get("ok"):
            why = result.get("reason")
            return f"The builder pressed Run. It failed: {why}"
        return (
            f"The builder pressed Run on the tables as they are now: {result['ran']} steps ran, "
            f"{result['reused']} copied, {len(result['moved'])} things moved since the last run."
        )
    if result and result.get("kind") == "current":  # the builder made an older version current
        if not result.get("ok"):
            return f"The builder tried to make version {result['version']} current. It failed."
        return (
            f"The builder made version {result['version']} current again, from version "
            f"{result['was']}. Nothing was deleted."
        )
    if result and result.get("changed") and result.get("plan"):
        return f"Kept a plan, version {result['version']}, with {len(result['steps'])} steps."
    if result and result.get("changed") and result.get("draft"):
        return f"Made a draft, version {result['version']}, with {len(result['steps'])} steps."
    if result and result.get("changed"):
        own = result.get("own")
        same = (
            ""
            if not own
            else " Same rows as the builder's query."
            if own["same"]
            else (" Not the same rows as the builder's query.")
        )
        return f"Saved version {result['version']} with {len(result['steps'])} steps.{same}"
    if result and result.get("visuals"):
        titles = ", ".join(v["title"] for v in result["visuals"])
        return f"Added to Explore: {titles}. The note did not change."
    return "Changed nothing."
