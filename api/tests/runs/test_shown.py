# The version shown, the draft and the one Undo goes back to, picked with no database.
from typing import Any

from api.notes.schema import Note
from api.runs.shown import Found, drafting_run, inputs_of, pick, pick_draft, pick_previous

NOTE = Note.model_validate(
    {"title": "t", "steps": [], "outputs": [], "checks": [], "assumptions": []}
)


def run(i: int, version: int, status: str = "ok", kept: bool = True) -> dict[str, Any]:
    return {"id": i, "version": version, "status": status, "inputs": {"a": f"h{i}"}, "kept": kept}


def found(versions: list[tuple[int, str]], runs: list[dict[str, Any]]) -> Found:
    docs = ("building", "current", "draft", "drafting", "plan")
    rows = [(n, s, NOTE if s in docs else None) for n, s in versions]
    return Found(rows, sorted(runs, key=lambda r: -r["id"]))


def test_the_current_version_with_its_latest_good_run() -> None:
    f = found([(2, "current"), (1, "old")], [run(1, 1), run(2, 2), run(3, 2, "failed")])
    shown = pick(f)
    assert shown is not None and (shown.version, shown.run_id, shown.status) == (2, 2, "current")
    assert inputs_of(f, 2) == {"a": "h2"} and inputs_of(f, None) == {}


def test_a_version_building_is_shown_before_the_current_one() -> None:
    f = found([(3, "building"), (2, "current")], [run(2, 2), run(4, 3, "running")])
    shown = pick(f)
    assert shown is not None and (shown.version, shown.run_id) == (3, 4)


def test_the_draft_needs_a_kept_good_run() -> None:
    f = found([(3, "draft"), (2, "current")], [run(2, 2), run(5, 3, kept=False), run(4, 3)])
    waiting = pick_draft(f)
    assert waiting is not None and (waiting.version, waiting.run_id) == (3, 4)
    assert pick_draft(found([(2, "current")], [run(2, 2)])) is None


def test_undo_goes_to_the_newest_older_version_still_kept() -> None:
    runs = [run(1, 1), run(2, 2, kept=False), run(3, 3)]
    assert pick_previous(found([(3, "current"), (2, "old"), (1, "old")], runs)) == 1
    assert pick_previous(found([(3, "current")], runs)) is None


def test_the_run_of_a_draft_being_made() -> None:
    f = found([(3, "drafting"), (2, "current")], [run(2, 2), run(6, 3, "running")])
    assert drafting_run(f) == 6
    assert drafting_run(found([(2, "current")], [run(2, 2)])) is None


def test_a_plan_is_shown_with_no_run_until_it_is_built() -> None:
    shown = pick(found([(1, "plan")], []))
    assert shown is not None and (shown.version, shown.run_id, shown.status) == (1, None, "plan")
    built = pick(found([(2, "current"), (1, "replaced")], [run(1, 2)]))
    assert built is not None and built.status == "current"


def test_after_make_current_undo_goes_back_to_the_version_you_were_on() -> None:
    runs = [run(1, 1), run(2, 2), run(3, 3)]
    made = found([(3, "old"), (2, "old"), (1, "current")], runs)
    assert pick_previous(made) is None  # nothing older than 1
    made.undo = (1, 3)
    assert pick_previous(made) == 3
    made.undo = (2, 3)  # left over from an earlier Make current: today's rule
    assert pick_previous(made) is None
    gone = found([(3, "old"), (1, "current")], [run(1, 1), run(3, 3, kept=False)])
    gone.undo = (1, 3)  # its tables were dropped: not offered
    assert pick_previous(gone) is None
