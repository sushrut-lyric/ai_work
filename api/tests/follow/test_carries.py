# What a step carries, one test per SELECT shape in cases.json phase_4, and the sample note.
from api.follow.carries import carries, check_keys
from api.notes.schema import Note, step_sql
from api.tests.reference import recorded, reference_note

COLS = {"a": ["id", "name", "city"], "b": ["id", "amount"]}


def test_a_bare_column_is_carried() -> None:
    assert carries("select name from a", ["name"], COLS) == {"name": ("a", "name")}


def test_a_renamed_column_is_carried_under_its_new_name() -> None:
    assert carries("select name as who from a", ["who"], COLS) == {"who": ("a", "name")}


def test_a_star_carries_every_column() -> None:
    found = carries("select * from a where city = 'Oslo'", ["id", "name", "city"], COLS)
    assert found == {"id": ("a", "id"), "name": ("a", "name"), "city": ("a", "city")}


def test_a_table_star_carries_that_tables_columns() -> None:
    found = carries("select x.* from a x join b on b.id = x.id", ["id", "name", "city"], COLS)
    assert found == {"id": ("a", "id"), "name": ("a", "name"), "city": ("a", "city")}


def test_a_computed_column_is_not_carried() -> None:
    found = carries("select upper(name) as name, id + 1 as id from a", ["name", "id"], COLS)
    assert found == {}


def test_group_by_carries_the_keys_not_the_aggregates() -> None:
    sql = "select city, count(*) as n from a group by city"
    assert carries(sql, ["city", "n"], COLS) == {"city": ("a", "city")}


def test_a_join_with_qualified_columns_reads_each_from_its_table() -> None:
    sql = "select x.name, y.amount from a x join b y on y.id = x.id"
    assert carries(sql, ["name", "amount"], COLS) == {
        "name": ("a", "name"),
        "amount": ("b", "amount"),
    }


def test_an_unqualified_column_two_tables_have_is_not_carried() -> None:
    sql = "select id, name from a join b using (id)"
    assert carries(sql, ["id", "name"], COLS) == {"name": ("a", "name")}


def test_with_carries_nothing() -> None:
    assert carries("with q as (select * from a) select name from q", ["name"], COLS) == {}


def test_union_carries_nothing() -> None:
    assert carries("select id from a union select id from b", ["id"], COLS) == {}


def test_a_subquery_in_from_carries_nothing() -> None:
    assert carries("select name from (select * from a) q", ["name"], COLS) == {}


def test_a_table_read_only_inside_exists_is_not_a_source() -> None:
    sql = "select x.* from a x where exists (select 1 from b where b.id = x.id)"
    found = carries(sql, ["id", "name", "city"], COLS)
    assert {t for t, _ in found.values()} == {"a"}


def test_sql_that_does_not_parse_carries_nothing() -> None:
    assert carries("select from where", ["x"], COLS) == {}


def test_the_sample_note_carries_what_the_follow_rule_needs() -> None:
    note = Note.model_validate(reference_note())
    view = recorded()["views"]["v1"]
    cols = {t["table"]: [c["name"] for c in t["columns"]] for t in recorded()["tables"]}
    cols |= {s["table"]: [c["name"] for c in s["run"]["columns"]] for s in view["steps"]}
    got = {s.id: carries(step_sql(s), cols[s.table], cols) for s in note.steps}
    assert got["s1"] == {
        "pod": ("sailing_schedule", "pod"),
        "planned_fob_date": ("sailing_schedule", "planned_fob_date"),
    }
    assert set(got["s3"]) == {"carrier", "pol", "container_size", "ocean_p2p", "asset"}
    assert got["s3"]["asset"] == ("container_options", "asset_id")
    assert {t for t, _ in got["s4"].values()} == {"rates_by_container"}  # not the schedule
    assert got["s5"]["port"] == ("carriers_that_sail", "pol") and "cost_usd" not in got["s5"]


def test_a_check_with_no_exists_ties_only_by_its_bare_columns() -> None:
    cols = {"t": ["a", "b", "n"]}
    found = check_keys(
        "select a, count(*) as n from t group by a having count(*) > 1", ["a", "n"], cols
    )
    assert found == {"t": {"a": "a"}}


def test_a_computed_column_ties_nothing_inside_exists() -> None:
    cols = {"t": ["a", "b"], "u": ["a", "b"]}
    q = "select upper(s.a) as a from t s where not exists (select 1 from u r where r.a = s.a)"
    assert check_keys(q, ["a"], cols) == {}
