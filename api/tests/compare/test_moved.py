# The comparison rules with no database: the columns compared, the view after a Run, what moved.
from typing import Any

from api.compare.compare import columns
from api.compare.moved import moved
from api.notes.view import build_view
from api.tables.schema import Table
from api.tests.notes.test_view import run_from, sample
from api.tests.reference import recorded


def col(name: str, kind: str = "text") -> dict[str, str]:
    return {"name": name, "type": kind}


def test_columns_in_common_added_and_removed_keep_the_order_of_each_side() -> None:
    common, added, removed = columns([col("a"), col("b"), col("c")], [col("c"), col("a"), col("d")])
    assert (common, added, removed) == (["c", "a"], ["d"], ["b"])


def test_a_column_whose_type_changed_is_removed_and_added_so_except_all_never_meets_two_types() -> (
    None
):
    common, added, removed = columns([col("a"), col("n", "integer")], [col("a"), col("n")])
    assert (common, added, removed) == (["a"], ["n"], ["n"])


def after_the_update() -> tuple[dict[str, Any], dict[str, Any]]:
    """The view after Run on the rates file a month later, built by rule, and the recorded one."""
    note, tables, v1 = sample()
    data = recorded()
    new = data["views"]["new"]
    newer = Table.model_validate(data["updated_table"])
    after = [newer if t.id == newer.id else t for t in tables]
    found = {
        o["id"]: {k: v for k, v in o["compare"].items() if k != "with"} for o in new["outputs"]
    }
    compared = {"with": "the last run", "against": 1, "outputs": found}
    base = (note, run_from(v1, tables))
    got = build_view(note, run_from(new, after), after, "current", base, compared)
    return got, new


def test_the_view_after_a_run_on_new_data_matches_the_recorded_one() -> None:
    got, expected = after_the_update()
    for key in ("steps", "outputs", "counts"):
        assert got[key] == expected[key], key
    # recorded.json is read only and older than `at` (G12), which test_view covers
    assert [{k: v for k, v in c.items() if k != "at"} for c in got["checks"]] == expected["checks"]


def test_what_moved_puts_the_check_that_now_fails_first_then_the_output() -> None:
    """N1 in evals/cases.json: the check on cost fails on 6 rows, 174 rows only on each side."""
    got, _ = after_the_update()
    lines = moved(got)
    first = lines[0]
    assert first["kind"] == "check" and first["warn"] is True
    assert first["now"] == {"state": "failed", "rows": 6} and first["was"]["state"] == "passed"
    output = next(x for x in lines if x["kind"] == "output")
    assert (output["compare"]["only_before"], output["compare"]["only_after"]) == (174, 174)
    assert [x for x in lines if x["kind"] == "step"] == []  # the row counts did not move
