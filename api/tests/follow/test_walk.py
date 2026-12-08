# The walk back, with no database: the columns each table upstream is matched on, sample note.
from api.follow.carries import carries, check_keys
from api.follow.follow import own_keys, row_filter, walk_back
from api.follow.steps import Step
from api.notes.schema import Note, step_sql
from api.tests.reference import recorded, reference_note


def sample_steps() -> tuple[list[Step], dict[str, list[str]]]:
    note = Note.model_validate(reference_note())
    view = recorded()["views"]["v1"]
    cols = {t["table"]: [c["name"] for c in t["columns"]] for t in recorded()["tables"]}
    cols |= {s["table"]: [c["name"] for c in s["run"]["columns"]] for s in view["steps"]}
    table_of = {t["id"]: t["table"] for t in recorded()["tables"]} | {
        s.id: s.table for s in note.steps
    }
    reads = {s["id"]: [table_of[r] for r in s["reads"]] for s in view["steps"]}
    steps = [
        Step(s.id, s.table, reads[s.id], carries(step_sql(s), cols[s.table], cols))
        for s in note.steps
    ]
    return steps, cols


def test_the_first_output_row_is_matched_as_the_answer_key_says() -> None:
    steps, cols = sample_steps()
    keys, stop = walk_back(steps, own_keys("ocean_carriers_priced", cols["ocean_carriers_priced"]))
    expect = recorded()["follow"]
    assert sorted(keys["carriers_that_sail"]) == ["asset", "carrier", "container_size", "pol"]
    assert keys["carriers_that_sail"]["pol"] == "port"
    assert sorted(keys["rates_this_quarter"]) == ["carrier", "container_size", "pol"]
    assert keys["container_options"] == {"asset_id": "asset"}
    assert sorted(keys["ocean_freight_rates"]) == ["carrier", "container_size", "pol"]
    assert keys["sailings_clean"] == {} and stop["sailings_clean"] == "s4"
    assert keys["sailing_schedule"] == {} and stop["sailing_schedule"] == "s1"
    assert expect  # the recording the counts are checked against in the browser test


def test_a_step_off_the_path_is_not_upstream() -> None:
    steps, cols = sample_steps()
    keys, _ = walk_back(steps, own_keys("rates_this_quarter", cols["rates_this_quarter"]))
    assert set(keys) == {"rates_this_quarter", "ocean_freight_rates"}


def test_a_row_is_the_filter_that_keeps_it() -> None:
    f = row_filter({"carrier": "Maersk", "asset": None})
    assert [(r.column, r.op, r.value) for r in f.rules] == [
        ("carrier", "is", "Maersk"),
        ("asset", "blank", ""),
    ]
    assert f.any is False


def test_a_check_ties_to_what_it_reads_and_the_walk_goes_on_from_there() -> None:
    steps, cols = sample_steps()
    c3 = next(c for c in reference_note()["checks"] if c["id"] == "c3")
    start = check_keys(c3["sql"], ["carrier", "pol", "sailings"], cols)
    # the GROUP BY keys tie to s1, and the NOT EXISTS pairs tie to s2
    assert start == {
        "sailings_clean": {"carrier": "carrier", "pol": "pol"},
        "rates_this_quarter": {"carrier": "carrier", "pol": "pol"},
    }
    keys, stop = walk_back(steps, start)
    assert keys["ocean_freight_rates"] == {"carrier": "carrier", "pol": "pol"}
    assert keys["sailing_schedule"] == {} and stop["sailing_schedule"] == "s1"
