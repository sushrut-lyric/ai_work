# The result block comes from what save_note did, never from what the model said.
from api.agent.ask.result import one_line, result_of


def save(ok: bool, **more: object) -> dict[str, object]:
    base: dict[str, object] = {
        "ok": ok,
        "version": 2 if ok else None,
        "problems": [],
        "steps": [],
        "checks": [],
        "assumptions": [],
        "outputs": 1,
        "diff": None,
        "check_titles": [
            {"id": "c1", "title": "No duplicates"},
            {"id": "c2", "title": "Has a rate"},
        ],
    }
    return base | more


def test_a_good_save_gives_the_version_steps_and_assumptions() -> None:
    good = save(
        True,
        steps=[
            {"id": "s1", "state": "ran", "rows": 5, "error": None},
            {"id": "s2", "state": "reused", "rows": 3, "error": None},
        ],
        checks=[{"id": "c1", "state": "failed", "rows": 2, "error": None}],
        assumptions=[{"text": "Latest quarter", "step": "s1"}],
    )
    block = result_of([good], None)
    assert block == {
        "changed": True,
        "draft": False,
        "plan": False,
        "version": 2,
        "outputs": 1,
        "steps": [
            {"id": "s1", "state": "ran", "rows": 5},
            {"id": "s2", "state": "reused", "rows": 3},
        ],
        "checks_failed": ["c1"],
        "checks": {
            "n": 1,
            "failed": [{"id": "c1", "title": "No duplicates", "rows": 2}],
            "errored": [],
        },
        "assumptions": [{"text": "Latest quarter", "step": "s1"}],
        "diff": None,
        "reran": 1,
        "own": None,
        "visuals": [],
    }


def test_a_build_from_a_pasted_query_carries_its_comparison() -> None:
    own = {"output": "o1", "rows_before": 912, "rows_after": 912, "same": True}
    block = result_of([save(True)], None, owns=[own])
    assert block["own"] == own
    assert "Same rows as the builder's query" in one_line(None, block)


def test_a_chart_changes_nothing_and_says_what_was_added() -> None:
    added = [{"id": "v1", "title": "Average cost by carrier", "kind": "bar", "on": "o1"}]
    block = result_of([], None, visuals=added)
    assert block["changed"] is False and block["visuals"] == added
    assert (
        one_line(None, block)
        == "Added to Explore: Average cost by carrier. The note did not change."
    )


def test_a_rebuild_counts_the_steps_that_ran_again_without_being_changed() -> None:
    steps = [{"id": f"s{i}", "state": "ran", "rows": 1, "error": None} for i in (1, 2, 3)]
    steps.append({"id": "s4", "state": "reused", "rows": 1, "error": None})
    moved = {"added": [], "modified": [{"id": "s1", "title": "x"}], "removed": []}
    block = result_of([save(True, steps=steps, diff=moved)], None)
    assert block["reran"] == 2 and block["diff"] == moved


def test_no_save_says_nothing_changed_whatever_the_text_was() -> None:
    assert result_of([], None) == {
        "changed": False,
        "reason": "The note is as it was.",
        "own": None,
        "visuals": [],
    }


def test_a_failed_save_names_the_problem() -> None:
    bad = save(False, problems=[{"where": "s2", "problem": "x is not an input."}])
    reason = result_of([bad], None)["reason"]
    assert "s2: x is not an input." in reason and "not kept" in reason


def test_a_failed_step_is_named_with_the_databases_words() -> None:
    bad = save(False, steps=[{"id": "s3", "state": "failed", "rows": None, "error": "no column"}])
    assert "Step s3 failed: no column" in result_of([bad], None)["reason"]


def test_a_later_good_save_wins_over_an_earlier_bad_one() -> None:
    assert result_of([save(False), save(True)], None)["changed"] is True


def test_the_reason_the_ask_stopped_is_used() -> None:
    assert result_of([save(False)], "Out of rounds.")["reason"] == "Out of rounds."


def test_the_one_line_for_the_chat_reminder() -> None:
    assert one_line("x", {"changed": True, "version": 3, "steps": [1, 2]}) == (
        "Saved version 3 with 2 steps."
    )
    assert one_line("x", {"changed": False, "reason": "no"}) == "Changed nothing."


def test_a_check_that_could_not_run_is_named_apart_from_one_that_failed() -> None:
    both = save(
        True,
        checks=[
            {"id": "c1", "state": "passed", "rows": 0, "error": None},
            {"id": "c2", "state": "error", "rows": None, "error": "column nope does not exist"},
        ],
    )
    block = result_of([both], None)
    assert block["checks"] == {
        "n": 2,
        "failed": [],
        "errored": [{"id": "c2", "title": "Has a rate", "error": "column nope does not exist"}],
    }
    assert block["checks_failed"] == ["c2"]


def test_a_plan_says_it_was_kept_and_nothing_ran() -> None:
    kept = save(True, plan=True, steps=[{"id": "s1", "state": "planned", "rows": None}])
    block = result_of([kept], None)
    assert block["plan"] is True and block["draft"] is False
    assert one_line(None, block) == "Kept a plan, version 2, with 1 steps."


def test_a_press_of_run_is_told_to_the_model_as_the_builder_s_and_not_its_own() -> None:
    ran = {"kind": "ran", "ok": True, "ran": 4, "reused": 1, "moved": [{}, {}]}
    assert one_line("", ran) == (
        "The builder pressed Run on the tables as they are now: 4 steps ran, 1 copied, "
        "2 things moved since the last run."
    )
    assert one_line("", {"kind": "ran", "ok": False, "reason": "s2: no column city"}).endswith(
        "It failed: s2: no column city"
    )
