# What the page says while an ask or a press of Run works: written from rows, never by the model.
from api.agent.state import status_line


def test_a_run_going_counts_its_steps() -> None:
    steps = {"s1": {"state": "reused"}, "s2": {"state": "running"}, "s3": {"state": "planned"}}
    assert status_line([], steps) == "Running step 2 of 3"


def test_after_the_steps_of_a_press_of_run_it_says_it_compares() -> None:
    assert status_line([{"kind": "compare"}], {}) == "Comparing with the last run"


def test_an_ask_that_has_not_started_a_run_reads_the_tables() -> None:
    assert status_line([{"kind": "model"}], {}) == "Reading the tables"
