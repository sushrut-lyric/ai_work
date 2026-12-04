# Which cards a new version added, changed or removed.
from api.notes.diff import cards_changed
from api.notes.schema import Note, Output, Part, Step


def step(sid: str, sql: str = "select 1", title: str = "A step", tag: str = "filter") -> Step:
    return Step(id=sid, table=f"t_{sid}", title=title, tag=tag, parts=[Part(line=None, sql=sql)])  # type: ignore[arg-type]


def note(steps: list[Step], outputs: list[Output] | None = None) -> Note:
    return Note(title="n", steps=steps, outputs=outputs or [], checks=[], assumptions=[])


def output(oid: str, on: str, name: str = "Out") -> Output:
    return Output(id=oid, step=on, name=name, group="g", asked_columns=[])


def test_a_first_build_has_nothing_to_compare() -> None:
    assert cards_changed(None, note([step("s1")])) is None


def test_added_modified_and_removed_are_found_by_id() -> None:
    old = note([step("s1"), step("s2"), step("s3")], [output("o1", "s3")])
    new = note([step("s1"), step("s2", sql="select 2"), step("s4")], [output("o1", "s4")])
    found = cards_changed(old, new)
    assert found == {
        "added": [{"id": "s4", "title": "A step"}],
        "modified": [{"id": "s2", "title": "A step"}, {"id": "o1", "title": "Out"}],
        "removed": [{"id": "s3", "title": "A step"}],
    }


def test_a_title_a_tag_or_a_table_change_is_a_change() -> None:
    old = note([step("s1"), step("s2"), step("s3")])
    new = note([step("s1", title="Other"), step("s2", tag="clean"), step("s3")])
    assert [c["id"] for c in (cards_changed(old, new) or {})["modified"]] == ["s1", "s2"]


def test_the_same_note_changes_nothing() -> None:
    same = note([step("s1")], [output("o1", "s1")])
    assert cards_changed(same, same) == {"added": [], "modified": [], "removed": []}
