# What change_note asks for, applied to the sample note, with no database.
from typing import Any

from api.changes.ops import apply, only_checks, parse
from api.notes.schema import Note
from api.tests.reference import reference_note

NOTHING: dict[str, Any] = {
    "say": "",
    "put_steps": [],
    "delete_steps": [],
    "put_outputs": [],
    "delete_outputs": [],
    "put_checks": [],
    "delete_checks": [],
    "put_assumptions": [],
}


def sample() -> Note:
    return Note.model_validate(reference_note())


def change(**fields: Any) -> Note:
    parsed, problems = parse(NOTHING | fields)
    assert parsed is not None and not problems
    note, problems = apply(sample(), parsed)
    assert not problems
    return note


def test_nothing_named_leaves_the_note_as_it_was() -> None:
    assert change() == sample()


def test_a_replaced_step_keeps_its_place_and_the_others_stay_byte_for_byte() -> None:
    s2 = sample().steps[1].model_dump() | {"title": "Keep Q3 rates"}
    got = change(put_steps=[{"step": s2, "after": ""}])
    assert [s.id for s in got.steps] == [s.id for s in sample().steps]
    assert got.steps[1].title == "Keep Q3 rates"
    assert [s for i, s in enumerate(got.steps) if i != 1] == [
        s for i, s in enumerate(sample().steps) if i != 1
    ]


def test_a_new_step_goes_after_the_one_named_or_first() -> None:
    new = sample().steps[0].model_dump() | {"id": "s9", "table": "extra"}
    after = change(put_steps=[{"step": new, "after": "s2"}])
    first = change(put_steps=[{"step": new, "after": ""}])
    assert [s.id for s in after.steps][:4] == ["s1", "s2", "s9", "s3"]
    assert first.steps[0].id == "s9"


def test_deleting_a_step_drops_its_assumptions() -> None:
    base = sample()
    on_s1 = [a for a in base.assumptions if a.step == "s1"]
    got = change(delete_steps=["s1"])
    assert "s1" not in [s.id for s in got.steps]
    assert len(got.assumptions) == len(base.assumptions) - len(on_s1)


def test_an_unknown_id_to_delete_is_a_problem() -> None:
    parsed, _ = parse(NOTHING | {"delete_checks": ["c42"]})
    assert parsed is not None
    _, problems = apply(sample(), parsed)
    assert problems == [{"where": "delete_checks", "problem": "There is no c42 to delete."}]


def test_a_check_put_and_one_deleted_change_only_checks() -> None:
    check = {"id": "c9", "on": "o1", "title": "A rule", "sql": "select 1 where false"}
    got = change(put_checks=[check], delete_checks=["c1"])
    assert [c.id for c in got.checks] == ["c2", "c3", "c9"]
    assert only_checks(sample(), got)
    assert not only_checks(sample(), change(delete_steps=["s1"]))


def test_an_assumption_is_not_repeated() -> None:
    again = sample().assumptions[0].model_dump()
    new = {"text": "Dollars at 1.33", "step": "s5"}
    got = change(put_assumptions=[again, new])
    assert len(got.assumptions) == len(sample().assumptions) + 1


def test_a_change_missing_a_list_is_refused_with_where() -> None:
    parsed, problems = parse({"say": "x"})
    assert parsed is None
    assert problems[0]["where"] == "put_steps"


def test_deleting_a_check_alone_changes_only_checks() -> None:
    gone = sample().checks[0].id
    got = change(delete_checks=[gone])
    assert gone not in [c.id for c in got.checks] and only_checks(sample(), got)
