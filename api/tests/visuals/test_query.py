# Tests for query.py: a form to one query by rule, and the guard in front of it. No database.
import json

import pytest

from api.tests.reference import NCT
from api.visuals.query import Form, problems, tidy, visual_sql

COLUMNS = [
    {"name": "carrier", "type": "text"},
    {"name": "container_size", "type": "text"},
    {"name": "port", "type": "text"},
    {"name": "cost_usd", "type": "decimal"},
]
TABLE = "ocean_carriers_priced"
# evals/cases.json phase_3 visuals: the query the server writes for each form
WRITES = {
    "v1": "SELECT round(avg(cost_usd), 2) AS value FROM ocean_carriers_priced",
    "v2": "SELECT carrier::text AS label, count(*) AS value FROM ocean_carriers_priced "
    "GROUP BY 1 ORDER BY 2 DESC NULLS LAST, 1 LIMIT 20",
    "v3": "SELECT port::text AS r, container_size::text AS c, round(avg(cost_usd), 2) AS value "
    "FROM ocean_carriers_priced GROUP BY 1, 2 ORDER BY 1, 2",
}
FORMS: dict[str, dict[str, str | None]] = {
    "v1": {"kind": "kpi", "agg": "avg", "measure": "cost_usd", "by": None, "across": None},
    "v2": {"kind": "bar", "agg": "count", "measure": None, "by": "carrier", "across": None},
    "v3": {
        "kind": "pivot",
        "agg": "avg",
        "measure": "cost_usd",
        "by": "port",
        "across": "container_size",
    },
}


def form(**parts: str | None) -> Form:
    return Form.model_validate(
        {"on": "o1", "title": "t", "kind": "bar", "agg": "count", "by": "carrier", **parts}
    )


@pytest.mark.parametrize("vid", ["v1", "v2", "v3"])
def test_each_kind_writes_the_query_of_the_answer_key(vid: str) -> None:
    f = Form.model_validate({"on": "o1", "title": "t", **FORMS[vid]})
    assert problems(f, COLUMNS) is None
    assert visual_sql(f, TABLE) == WRITES[vid]


def test_the_answer_key_still_says_what_this_test_says() -> None:
    cases = NCT / "evals" / "cases.json"
    if not cases.exists():
        pytest.skip("evals/cases.json is not beside the repo")
    for v in json.loads(cases.read_text())["phase_3"]["visuals"]:
        assert FORMS[v["id"]] == v["form"] and WRITES[v["id"]] == v["query_the_server_writes"]


@pytest.mark.parametrize(
    ("parts", "says"),
    [
        ({"kind": "pie"}, "not a kind"),
        ({"agg": "median"}, "not something to show"),
        ({"agg": "sum", "measure": None}, "number column to add up"),
        ({"agg": "sum", "measure": "carrier"}, "not a number column"),
        ({"by": "ship"}, "not a column"),
        ({"by": "carrier; drop table x"}, "not a column"),
        ({"kind": "pivot", "across": None}, "second column"),
        ({"kind": "pivot", "across": "carrier"}, "second column"),
    ],
)
def test_the_guard_refuses_what_the_table_does_not_have(
    parts: dict[str, str | None], says: str
) -> None:
    why = problems(form(**parts), COLUMNS)
    assert why is not None and says in why


def test_the_agents_empty_strings_and_unused_parts_are_dropped() -> None:
    tidied = tidy(form(kind="kpi", agg="count", measure="cost_usd", by="carrier", across=""))
    assert (tidied.measure, tidied.by, tidied.across) == (None, None, None)
    assert visual_sql(tidied, TABLE) == "SELECT count(*) AS value FROM ocean_carriers_priced"


def test_a_name_that_is_not_plain_never_reaches_the_sql() -> None:
    with pytest.raises(ValueError):
        visual_sql(form(), 'x"; drop table y; --')
