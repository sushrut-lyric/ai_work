# A draft marked against the current version, with no database: the drafts recorded in the design.
from typing import Any

import pytest

from api.notes.schema import Note
from api.notes.view import build_view
from api.tables.schema import Table
from api.tests.notes.test_view import run_from
from api.tests.reference import recorded

KEYS = ("mark", "was")


def note_of(view: dict[str, Any]) -> Note:
    """The note a recorded view was drawn from, without its deleted cards."""

    def kept(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [c for c in cards if c.get("mark") != "deleted"]

    return Note.model_validate(
        {
            "title": view["title"],
            "steps": [
                {k: s[k] for k in ("id", "table", "title", "tag", "parts")}
                for s in kept(view["steps"])
            ],
            "outputs": [
                {k: o[k] for k in ("id", "step", "name", "group", "asked_columns")}
                for o in kept(view["outputs"])
            ],
            "checks": [
                {k: c[k] for k in ("id", "on", "title", "sql")} for c in kept(view["checks"])
            ],
            "assumptions": view["assumptions"],
        }
    )


def draft_view(name: str) -> tuple[dict[str, Any], dict[str, Any]]:
    data = recorded()
    tables = [Table.model_validate(t) for t in data["tables"]]
    base_view, want = data["views"]["v1"], data["views"][f"draft:{name}"]
    base = (note_of(base_view), run_from(base_view, tables))
    ran = {
        "steps": {s["id"]: s["run"] | {"reads": []} for s in want["steps"]},
        "checks": {c["id"]: c["run"] | {"reads": []} for c in want["checks"]},
    }
    alive = run_from(
        {
            "steps": [s for s in want["steps"] if s["mark"] != "deleted"],
            "checks": [c for c in want["checks"] if c["mark"] != "deleted"],
        },
        tables,
    )
    ran["steps"].update(alive["steps"])
    ran["checks"].update(alive["checks"])
    got = build_view(note_of(want), ran, tables, "draft", base)
    return got, want


@pytest.mark.parametrize("name", ["q3", "del", "out", "few"])
def test_marks_and_was_match_the_recorded_draft(name: str) -> None:
    got, want = draft_view(name)
    for kind in ("steps", "outputs", "checks"):
        assert [c["id"] for c in got[kind]] == [c["id"] for c in want[kind]], kind
        for g, w in zip(got[kind], want[kind], strict=True):
            assert {k: g[k] for k in KEYS} == {k: w[k] for k in KEYS}, (kind, g["id"])
    assert got["counts"] == want["counts"]


def test_a_deleted_step_stays_in_its_group_and_place() -> None:
    got, want = draft_view("del")
    assert [g["steps"] for g in got["groups"]] == [g["steps"] for g in want["groups"]]
    assert got["steps"][0]["id"] == "s1" and got["steps"][0]["mark"] == "deleted"


def test_a_modified_line_keeps_what_it_was() -> None:
    got, _ = draft_view("q3")
    s2 = next(s for s in got["steps"] if s["id"] == "s2")
    changed = [p for p in s2["was"]["parts"] if p["mark"] == "modified"]
    assert changed == [
        {
            "mark": "modified",
            "line": "Keep rates for the quarter 2026Q3",
            "sql": "WHERE atd_quarter = '2026Q3'",
            "was_line": "Keep rates for the quarter 2026Q2",
            "was_sql": "WHERE atd_quarter = '2026Q2'",
        }
    ]


def test_without_a_base_nothing_is_marked() -> None:
    got, _ = draft_view("q3")
    plain = build_view(note_of(recorded()["views"]["v1"]), {}, [])
    assert plain["counts"] is None and all(s["mark"] is None for s in plain["steps"])
    assert got["counts"] is not None
