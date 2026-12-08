# The run rule against Postgres: schema per run, hash and copy, a failed step, checks, the role.
from typing import Any

import psycopg
import pytest

from api import db
from api.notes import store as notes
from api.notes.schema import Note
from api.runs import runner, schemas, store
from api.tables import store as tables
from api.tables.schema import Table
from api.tests.workspace import NOTE_ID

pytestmark = pytest.mark.usefixtures("database")


def make_note(*steps: tuple[str, str], checks: list[dict[str, str]] | None = None) -> Note:
    """Steps are (table, sql); ids are s1, s2, ..."""
    return Note.model_validate(
        {
            "title": "t",
            "steps": [
                {
                    "id": f"s{i}",
                    "table": t,
                    "title": "x",
                    "tag": "clean",
                    "parts": [{"line": None, "sql": q}],
                }
                for i, (t, q) in enumerate(steps, start=1)
            ],
            "outputs": [
                {
                    "id": "o1",
                    "step": f"s{len(steps)}",
                    "name": "n",
                    "group": "g",
                    "asked_columns": [],
                }
            ],
            "checks": checks or [],
            "assumptions": [],
        }
    )


def state(run_id: int) -> dict[str, Any]:
    with db.connection() as conn:
        return store.state_of(conn, run_id)


def schema_exists(run_id: int) -> bool:
    with db.connection() as conn:
        found = conn.execute("select 1 from pg_namespace where nspname = %s", (f"r_{run_id}",))
        return found.fetchone() is not None


def two_steps(workspace: list[Table]) -> Note:
    orders, customers = (t.table for t in workspace)
    return make_note(
        ("big", f"select * from {orders} where amount >= 20"),
        ("with_city", f"select b.id, c.city from big b join {customers} c using (customer)"),
    )


def test_steps_run_in_order_and_record_rows_and_columns(workspace: list[Table]) -> None:
    result = runner.run_version(NOTE_ID, 1, two_steps(workspace), workspace, None)
    assert result.ok and result.error is None
    run = state(result.run_id)
    assert [run["steps"][s]["state"] for s in ("s1", "s2")] == ["ran", "ran"]
    assert run["steps"]["s1"]["rows"] == 3
    assert run["steps"]["s2"]["rows"] == 2  # the row with no customer drops out of the join
    assert run["steps"]["s2"]["columns"] == [
        {"name": "id", "type": "integer"},
        {"name": "city", "type": "text"},
    ]
    assert run["steps"]["s2"]["reads"] == ["big", workspace[1].table]
    assert schema_exists(result.run_id)


def test_the_same_note_again_copies_every_step(workspace: list[Table]) -> None:
    note = two_steps(workspace)
    first = runner.run_version(NOTE_ID, 1, note, workspace, None)
    second = runner.run_version(NOTE_ID, 2, note, workspace, first.run_id)
    run = state(second.run_id)
    assert [run["steps"][s]["state"] for s in ("s1", "s2")] == ["reused", "reused"]
    assert run["steps"]["s2"]["rows"] == 2
    assert run["steps"]["s1"]["hash"] == state(first.run_id)["steps"]["s1"]["hash"]


def test_a_changed_step_and_what_reads_it_run_again(workspace: list[Table]) -> None:
    orders, customers = (t.table for t in workspace)
    first = runner.run_version(NOTE_ID, 1, two_steps(workspace), workspace, None)
    changed = make_note(
        ("big", f"select * from {orders} where amount >= 30"),
        ("with_city", f"select b.id, c.city from big b join {customers} c using (customer)"),
    )
    second = runner.run_version(NOTE_ID, 2, changed, workspace, first.run_id)
    run = state(second.run_id)
    assert [run["steps"][s]["state"] for s in ("s1", "s2")] == ["ran", "ran"]
    assert run["steps"]["s1"]["rows"] == 2
    assert run["steps"]["s2"]["hash"] != state(first.run_id)["steps"]["s2"]["hash"]


def test_a_step_that_did_not_change_is_copied_next_to_one_that_did(
    workspace: list[Table],
) -> None:
    orders, customers = (t.table for t in workspace)
    first = runner.run_version(NOTE_ID, 1, two_steps(workspace), workspace, None)
    changed = make_note(
        ("big", f"select * from {orders} where amount >= 20"),
        ("with_city", f"select b.id, c.city from big b join {customers} c using (customer)"),
        ("extra", "select count(*) as n from with_city"),
    )
    second = runner.run_version(NOTE_ID, 2, changed, workspace, first.run_id)
    run = state(second.run_id)
    assert [run["steps"][s]["state"] for s in ("s1", "s2", "s3")] == ["reused", "reused", "ran"]


def test_a_failed_step_stops_the_run_with_the_databases_words(workspace: list[Table]) -> None:
    orders = workspace[0].table
    note = make_note(
        ("a", f"select * from {orders}"),
        ("b", "select nothing_here from a"),
        ("c", "select * from b"),
    )
    result = runner.run_version(NOTE_ID, 1, note, workspace, None)
    assert not result.ok
    assert result.error is not None and "nothing_here" in result.error
    run = state(result.run_id)
    assert [run["steps"][s]["state"] for s in ("s1", "s2", "s3")] == ["ran", "failed", "planned"]
    assert "nothing_here" in run["steps"]["s2"]["error"]
    assert not schema_exists(result.run_id)


def test_a_step_that_makes_too_many_rows_fails(
    workspace: list[Table], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("api.settings.MAX_STEP_ROWS", 2)
    result = runner.run_version(NOTE_ID, 1, two_steps(workspace), workspace, None)
    assert not result.ok and "at most 2" in (result.error or "")


def test_checks_pass_fail_or_error_and_none_stops_the_run(workspace: list[Table]) -> None:
    orders = workspace[0].table
    checks = [
        {"id": "c1", "on": "s1", "title": "x", "sql": "select * from a where amount < 0"},
        {"id": "c2", "on": "s1", "title": "x", "sql": "select * from a where amount > 10;"},
        {"id": "c3", "on": "s1", "title": "x", "sql": "select nope from a"},
    ]
    note = make_note(("a", f"select * from {orders}"), checks=checks)
    result = runner.run_version(NOTE_ID, 1, note, workspace, None)
    assert result.ok  # a failed check is a result, not a failed run
    run = state(result.run_id)["checks"]
    assert (run["c1"]["state"], run["c1"]["rows"]) == ("passed", 0)
    assert (run["c2"]["state"], run["c2"]["rows"]) == ("failed", 3)
    assert run["c3"]["state"] == "error" and "nope" in run["c3"]["error"]


def test_the_runner_role_cannot_read_app_or_raw(
    workspace: list[Table],
) -> None:
    result = runner.run_version(NOTE_ID, 1, two_steps(workspace), workspace, None)
    for query in (
        "select * from app.notes",
        f"select * from {workspace[0].home}.{workspace[0].table}",
    ):
        with (
            pytest.raises(psycopg.errors.InsufficientPrivilege),
            db.as_runner(f"r_{result.run_id}") as conn,
        ):
            conn.execute(query)


def test_the_runner_role_cannot_write_to_an_input(workspace: list[Table]) -> None:
    result = runner.run_version(NOTE_ID, 1, two_steps(workspace), workspace, None)
    with pytest.raises(psycopg.errors.Error), db.as_runner(f"r_{result.run_id}") as conn:
        conn.execute(f"delete from {workspace[0].table}")


def test_a_scratch_schema_sees_inputs_and_the_steps_of_a_run(workspace: list[Table]) -> None:
    result = runner.run_version(NOTE_ID, 1, two_steps(workspace), workspace, None)
    schemas.make_scratch("zz_scratch", workspace, result.run_id)
    try:
        with db.as_runner("zz_scratch") as conn:
            assert conn.execute("select count(*) from big").fetchone() == (3,)
            assert conn.execute(f"select count(*) from {workspace[0].table}").fetchone() == (4,)
    finally:
        schemas.drop(["zz_scratch"])


def test_only_the_last_good_runs_are_kept(workspace: list[Table]) -> None:
    """The runs of the current version, the one before it and the draft, as a note keeps them."""
    note = two_steps(workspace)
    ids = []
    previous = None
    for status in ("current", "current", "current", "draft"):
        with db.connection() as conn:
            notes.ensure(conn, NOTE_ID)
            n = notes.create_version(conn, NOTE_ID, note, None)
        run = runner.run_version(NOTE_ID, n, note, workspace, previous)
        with db.connection() as conn:
            if status == "current":
                notes.make_current(conn, NOTE_ID, n)
                previous = run.run_id
            else:
                notes.set_status(conn, NOTE_ID, n, status)
        ids.append(run.run_id)
    schemas.prune(NOTE_ID)
    assert [schema_exists(i) for i in ids] == [False, True, True, True]


def test_a_run_still_running_at_startup_is_interrupted_and_its_schema_dropped(
    workspace: list[Table],
) -> None:
    with db.connection() as conn:
        run_id = store.create_run(conn, NOTE_ID, 1, {}, [("s1", "a", [])], [])
        schemas.make(conn, f"r_{run_id}", workspace)
    assert schema_exists(run_id)
    schemas.recover()
    assert not schema_exists(run_id)
    with db.connection() as conn:
        row = conn.execute("select status from app.runs where id = %s", (run_id,)).fetchone()
    assert row == ("interrupted",)


def test_a_table_no_step_reads_can_be_deleted_while_runs_are_kept(workspace: list[Table]) -> None:
    orders, customers = workspace
    note = make_note(("big", f"select * from {orders.table} where amount >= 20"))
    assert runner.run_version(NOTE_ID, 1, note, workspace, None).ok
    with db.connection() as conn:
        tables.delete(conn, {"note_id": NOTE_ID, "id": customers.id, "name": customers.table})
    with pytest.raises(psycopg.errors.DependentObjectsStillExist), db.connection() as conn:
        tables.delete(conn, {"note_id": NOTE_ID, "id": orders.id, "name": orders.table})


def test_views_old_runs_made_on_tables_they_never_read_are_dropped(workspace: list[Table]) -> None:
    orders, customers = workspace
    note = make_note(("big", f"select * from {orders.table} where amount >= 20"))
    run = runner.run_version(NOTE_ID, 1, note, workspace, None)
    with db.connection() as conn:  # what a run made before it viewed only the tables it reads
        schemas.make_view(conn, f"r_{run.run_id}", customers)
    schemas.drop_unread_inputs()
    with db.connection() as conn:
        tables.delete(conn, {"note_id": NOTE_ID, "id": customers.id, "name": customers.table})
    with pytest.raises(psycopg.errors.DependentObjectsStillExist), db.connection() as conn:
        tables.delete(conn, {"note_id": NOTE_ID, "id": orders.id, "name": orders.table})


def test_a_question_after_a_change_that_renames_a_column_reads_the_new_name(
    workspace: list[Table],
) -> None:
    """Eval C8: a draft renamed a column, and the ask's views onto the steps could not follow."""
    orders = workspace[0].table
    first = runner.run_version(
        NOTE_ID, 1, make_note(("big", f"select id from {orders}")), workspace, None
    )
    renamed = make_note(("big", f"select id as order_id from {orders}"))
    second = runner.run_version(NOTE_ID, 2, renamed, workspace, first.run_id)
    scratch = "a_test_rename"
    try:
        assert schemas.make_scratch(scratch, workspace, first.run_id) == ["big"]
        schemas.expose(scratch, second.run_id, ["big"])
        with db.as_runner(scratch) as conn:
            found = conn.execute("select * from big limit 0")
            assert [c.name for c in found.description or []] == ["order_id"]
    finally:
        schemas.drop([scratch])
