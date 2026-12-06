# Two runs compared in Postgres: EXCEPT ALL both ways, as multisets, and the rows only one side has.
from api import db
from api.compare.compare import Side, compare_runs, rows_only_in
from api.notes.schema import Note
from api.runs import runner
from api.runs import store as runs
from api.tables.schema import Table
from api.tests.runs.test_runner import make_note
from api.tests.workspace import NOTE_ID


def ran(version: int, note: Note, tables: list[Table], previous: int | None = None) -> Side:
    made = runner.run_version(NOTE_ID, version, note, tables, previous)
    assert made.ok, made.error
    with db.connection() as conn:
        return Side(made.run_id, note, runs.state_of(conn, made.run_id))


def test_the_same_rows_in_another_order_are_the_same(workspace: list[Table]) -> None:
    orders = workspace[0].table
    before = ran(1, make_note(("o", f"select id, amount from {orders} order by id")), workspace)
    after = ran(2, make_note(("o", f"select amount, id from {orders} order by id desc")), workspace)
    found = compare_runs(before, after, "now")
    assert found["with"] == "now" and found["against"] == before.run_id
    assert found["outputs"]["o1"] == {
        "rows_before": 4,
        "rows_after": 4,
        "only_before": 0,
        "only_after": 0,
        "columns_added": [],
        "columns_removed": [],
        "same": True,
    }


def test_a_changed_row_is_one_only_before_and_one_only_after(workspace: list[Table]) -> None:
    orders = workspace[0].table
    before = ran(1, make_note(("o", f"select id, amount from {orders}")), workspace)
    changed = f"select id, case when id = 2 then 99 else amount end as amount from {orders}"
    after = ran(2, make_note(("o", changed)), workspace)
    c = compare_runs(before, after, "now")["outputs"]["o1"]
    assert (c["only_before"], c["only_after"], c["same"]) == (1, 1, False)
    b, a = before.run["steps"]["s1"], after.run["steps"]["s1"]
    gone = rows_only_in((before.run_id, b), (after.run_id, a), "before", 100)
    new = rows_only_in((before.run_id, b), (after.run_id, a), "after", 100)
    assert (gone.total, gone.rows) == (1, [["2", "20"]])
    assert (new.total, new.rows) == (1, [["2", "99"]])


def test_a_duplicate_row_counts_as_a_multiset(workspace: list[Table]) -> None:
    orders = workspace[0].table
    before = ran(1, make_note(("o", f"select customer from {orders}")), workspace)
    after = ran(2, make_note(("o", f"select distinct customer from {orders}")), workspace)
    c = compare_runs(before, after, "now")["outputs"]["o1"]
    assert (c["rows_before"], c["rows_after"], c["only_before"], c["only_after"]) == (4, 3, 1, 0)


def test_a_column_added_is_not_the_same_even_with_the_same_rows(workspace: list[Table]) -> None:
    orders = workspace[0].table
    before = ran(1, make_note(("o", f"select id from {orders}")), workspace)
    after = ran(2, make_note(("o", f"select id, amount from {orders}")), workspace)
    c = compare_runs(before, after, "now")["outputs"]["o1"]
    assert c["columns_added"] == ["amount"] and c["only_before"] == 0 and c["same"] is False
