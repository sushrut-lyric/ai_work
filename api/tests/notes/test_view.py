# The view rules, with no database: the sample note against the view recorded by evals/record.py.
from typing import Any

from api.notes.schema import Note
from api.notes.view import build_view
from api.runs.validate import planned
from api.tables.schema import Table
from api.tests.reference import recorded, reference_note


def run_from(view: dict[str, Any], tables: list[Table]) -> dict[str, Any]:
    """The run rows the runner writes, rebuilt from a recorded view."""
    table_of = {t.id: t.table for t in tables} | {s["id"]: s["table"] for s in view["steps"]}
    steps = {
        s["id"]: s["run"] | {"reads": [table_of[r] for r in s["reads"]]} for s in view["steps"]
    }
    checks = {
        c["id"]: c["run"] | {"reads": [table_of[r] for r in c["reads"]]} for c in view["checks"]
    }
    return {"steps": steps, "checks": checks}


def sample() -> tuple[Note, list[Table], dict[str, Any]]:
    data = recorded()
    tables = [Table.model_validate(t) for t in data["tables"]]
    return Note.model_validate(reference_note()), tables, data["views"]["v1"]


def test_the_view_matches_the_recorded_one() -> None:
    note, tables, expected = sample()
    got = build_view(note, run_from(expected, tables), tables)
    for key in ("title", "status", "steps", "outputs", "groups", "edges"):
        assert got[key] == expected[key], key
    assert [{k: v for k, v in c.items() if k != "at"} for c in got["checks"]] == expected["checks"]
    assert [c["at"] for c in got["checks"]] == ["s5", "s5", "s4"]  # c1 and c2 are on o1, its step
    assert [{k: v for k, v in i.items() if k != "read_by"} for i in got["inputs"]] == expected[
        "inputs"
    ]
    assert got["assumptions"] == expected["assumptions"]


def test_an_input_names_the_steps_that_read_it() -> None:
    note, tables, expected = sample()
    got = build_view(note, run_from(expected, tables), tables)
    for i in got["inputs"]:
        readers = [s["id"] for s in got["steps"] if i["id"] in s["reads"]]
        assert i["read_by"] == readers
        assert i["used"] == bool(readers)
    assert all(i["read_by"] for i in got["inputs"])


def test_a_filter_says_how_many_rows_it_removed() -> None:
    note, tables, expected = sample()
    got = build_view(note, run_from(expected, tables), tables)
    step = next(s for s in got["steps"] if s["id"] == "s2")
    assert step["removed"] == 1184 - step["run"]["rows"] > 0


def test_a_column_first_seen_is_where_it_appears() -> None:
    note, tables, expected = sample()
    got = build_view(note, run_from(expected, tables), tables)
    seen = {c["name"]: c["first_seen"] for c in got["outputs"][0]["columns"]}
    assert seen["asset"] == "s3"
    assert seen["carrier"] == "t_ocean_freight_rates"
    assert seen["cost_usd"] == "s5"


def test_a_missing_asked_column_is_listed() -> None:
    note, tables, expected = sample()
    note.outputs[0].asked_columns.append("weight")
    got = build_view(note, run_from(expected, tables), tables)
    assert got["outputs"][0]["missing"] == ["weight"]


def test_a_table_no_step_reads_is_not_used() -> None:
    note, tables, expected = sample()
    extra = tables[0].model_copy(update={"id": "t_extra", "table": "extra"})
    got = build_view(note, run_from(expected, tables), [*tables, extra])
    assert [i["used"] for i in got["inputs"]] == [True, True, True, False]


def test_a_step_that_has_not_run_is_planned() -> None:
    note, tables, _ = sample()
    got = build_view(note, {}, tables)
    assert {s["run"]["state"] for s in got["steps"]} == {"planned"}
    assert got["outputs"][0]["missing"] == []
    assert got["edges"][-1] == {"from": note.checks[-1].on, "to": note.checks[-1].id}


def test_a_step_no_output_needs_goes_in_the_loose_group() -> None:
    note, tables, expected = sample()
    note.outputs[0].step = "s3"
    got = build_view(note, run_from(expected, tables), tables)
    assert got["groups"][-1]["id"] == "g0"
    assert got["groups"][-1]["steps"] == ["s1", "s4", "s5"]


def test_a_plan_draws_its_lines_from_the_sql_with_nothing_run() -> None:
    note, tables, expected = sample()
    got = build_view(note, planned(note, [t.table for t in tables]), tables, "plan")
    assert got["status"] == "plan"
    assert all(s["run"]["state"] == "planned" and s["run"]["rows"] is None for s in got["steps"])
    assert got["edges"] == expected["edges"] and got["groups"] == expected["groups"]


def test_the_loose_group_shows_the_tables_its_steps_read() -> None:
    """A note with checks and no output (Fewer steps, G8) still draws the tables it reads."""
    note, tables, expected = sample()
    note.outputs = []
    note.checks = [c for c in note.checks if c.on.startswith("s")]
    got = build_view(note, run_from(expected, tables), tables)
    assert [g["id"] for g in got["groups"]] == ["g0"]
    read = {r for s in got["steps"] for r in s["reads"] if r.startswith("t_")}
    assert set(got["groups"][0]["inputs"]) == read == {t.id for t in tables}


def test_a_table_only_a_check_reads_is_used_and_names_the_check() -> None:
    note, tables, expected = sample()
    extra = tables[0].model_copy(update={"id": "t_extra", "table": "extra"})
    ran = run_from(expected, tables)
    ran["checks"]["c3"]["reads"].append("extra")
    got = build_view(note, ran, [*tables, extra])
    found = next(i for i in got["inputs"] if i["id"] == "t_extra")
    assert (found["used"], found["read_by"]) == (True, ["c3"])
    group = next(g for g in got["groups"] if "s4" in g["steps"])  # c3 sits beside s4
    assert "t_extra" in group["inputs"]
