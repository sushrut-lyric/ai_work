# One test for each rule of validate: what may run as a step, a check or a query.
from api.notes.schema import Note
from api.runs.validate import problems, reads_of, sql_problem
from api.tests.reference import reference_note

INPUTS = {"orders", "customers"}


def note_with(*steps: tuple[str, str, str], checks: list[dict[str, str]] | None = None) -> Note:
    return Note.model_validate(
        {
            "title": "t",
            "steps": [
                {
                    "id": i,
                    "table": t,
                    "title": "x",
                    "tag": "clean",
                    "parts": [{"line": None, "sql": q}],
                }
                for i, t, q in steps
            ],
            "outputs": [
                {"id": "o1", "step": steps[-1][0], "name": "n", "group": "g", "asked_columns": []}
            ],
            "checks": checks or [],
            "assumptions": [],
        }
    )


def test_the_sample_note_has_no_problems() -> None:
    note = Note.model_validate(reference_note())
    names = ["sailing_schedule", "ocean_freight_rates", "container_options"]
    assert problems(note, names) == []


def test_one_select_is_fine() -> None:
    assert sql_problem("select * from orders", INPUTS) is None
    assert sql_problem("with a as (select 1) select * from a", INPUTS) is None
    assert sql_problem("select 1 union all select 2", INPUTS) is None


def test_two_statements_are_refused() -> None:
    assert "exactly one" in (sql_problem("select 1; select 2", INPUTS) or "")


def test_a_statement_that_is_not_a_select_is_refused() -> None:
    assert sql_problem("delete from orders", INPUTS)
    assert sql_problem("drop table orders", INPUTS)
    assert sql_problem("create table x as select 1", INPUTS)


def test_into_and_for_update_are_refused() -> None:
    assert "only read" in (sql_problem("select * into x from orders", INPUTS) or "")
    assert "only read" in (sql_problem("select * from orders for update", INPUTS) or "")


def test_a_write_inside_a_cte_is_refused() -> None:
    query = "with d as (delete from orders returning *) select * from d"
    assert sql_problem(query, INPUTS)


def test_a_table_that_is_not_known_is_refused() -> None:
    assert "nothing is not an input" in (sql_problem("select * from nothing", INPUTS) or "")


def test_a_schema_in_front_of_a_name_is_refused() -> None:
    assert "schema in front" in (sql_problem("select * from raw.orders", INPUTS) or "")
    assert "schema in front" in (sql_problem("select * from app.notes", INPUTS) or "")


def test_a_cte_name_is_not_an_unknown_table() -> None:
    assert sql_problem("with x as (select 1 as a) select a from x", INPUTS) is None


def test_denied_functions_are_refused() -> None:
    for query in (
        "select pg_sleep(5)",
        "select set_config('a','b',false)",
        "select current_setting('a')",
        "select lo_import('/etc/passwd')",
        "select query_to_xml('select 1', true, true, '')",
    ):
        assert "not allowed" in (sql_problem(query, INPUTS) or ""), query


def test_text_that_is_not_sql_is_refused() -> None:
    assert "not SQL" in (sql_problem("select from from", INPUTS) or "")


def test_reads_of_lists_known_tables_in_the_order_named() -> None:
    query = "select * from customers c join orders o on o.c = c.id"
    assert reads_of(query, INPUTS) == ["customers", "orders"]


def test_reads_of_skips_a_cte_with_a_known_name() -> None:
    assert reads_of("with orders as (select 1) select * from orders", INPUTS) == []


def test_an_empty_note_needs_steps_and_outputs() -> None:
    empty = Note.model_validate(
        {"title": "t", "steps": [], "outputs": [], "checks": [], "assumptions": []}
    )
    found = [p["problem"] for p in problems(empty, [])]
    assert "A note needs at least one step." in found
    assert "A note needs at least one output or one check." in found


def test_a_note_that_only_verifies_needs_no_output() -> None:
    only = Note.model_validate(
        {
            "title": "t",
            "steps": [
                {
                    "id": "s1",
                    "table": "a",
                    "title": "x",
                    "tag": "filter",
                    "parts": [{"line": None, "sql": "select 1 as n"}],
                }
            ],
            "outputs": [],
            "checks": [
                {"id": "c1", "on": "s1", "title": "n is one", "sql": "select * from a where n <> 1"}
            ],
            "assumptions": [],
        }
    )
    assert not [p for p in problems(only, []) if p["where"] == "note"]


def test_too_many_steps_and_checks() -> None:
    steps = [(f"s{i}", f"t{i}", "select 1") for i in range(41)]
    checks = [
        {"id": f"c{i}", "on": "s1", "title": "x", "sql": "select 1 where false"} for i in range(7)
    ]
    found = [p["problem"] for p in problems(note_with(*steps, checks=checks), [])]
    assert any("at most 40 steps" in p for p in found)
    assert any("at most 6 checks" in p for p in found)


def test_repeated_ids_and_table_names() -> None:
    note = note_with(("s1", "a", "select 1"), ("s1", "b", "select 1"), ("s3", "a", "select 2"))
    found = [p["problem"] for p in problems(note, [])]
    assert any("id s1 is used by more than one step" in p for p in found)
    assert any("table name a is used by more than one step" in p for p in found)


def test_table_names_must_be_snake_case_and_not_an_input() -> None:
    found = [p["problem"] for p in problems(note_with(("s1", "Bad Name", "select 1")), [])]
    assert any("lower snake case" in p for p in found)
    found = [p["problem"] for p in problems(note_with(("s1", "orders", "select 1")), ["orders"])]
    assert any("already the name of an input" in p for p in found)


def test_a_step_may_read_an_earlier_step_but_not_a_later_one() -> None:
    ok = note_with(("s1", "a", "select * from orders"), ("s2", "b", "select * from a"))
    assert problems(ok, ["orders"]) == []
    late = note_with(("s1", "a", "select * from b"), ("s2", "b", "select * from orders"))
    assert any(p["where"] == "s1" for p in problems(late, ["orders"]))


def test_dangling_references() -> None:
    note = Note.model_validate(
        {
            "title": "t",
            "steps": [
                {
                    "id": "s1",
                    "table": "a",
                    "title": "x",
                    "tag": "clean",
                    "parts": [{"line": None, "sql": "select 1"}],
                }
            ],
            "outputs": [{"id": "o1", "step": "s9", "name": "n", "group": "g", "asked_columns": []}],
            "checks": [{"id": "c1", "on": "s7", "title": "x", "sql": "select 1 where false"}],
            "assumptions": [{"text": "x", "step": "s8"}],
        }
    )
    found = {p["where"] for p in problems(note, [])}
    assert {"o1", "c1", "assumptions"} <= found


def test_a_check_may_read_any_step() -> None:
    check = {"id": "c1", "on": "s1", "title": "x", "sql": "select * from a where false;"}
    assert problems(note_with(("s1", "a", "select 1"), checks=[check]), []) == []
