# Checks written by rule, with no database: each kind's title and SQL, and values only as literals.
import pytest

from api.checks.rules import Rule, written
from api.errors import AppError
from api.runs.validate import sql_problem
from api.tables.lens import Filter
from api.tables.lens import Rule as LensRule
from api.visuals.query import Form

COLS = [
    {"name": "carrier", "type": "text"},
    {"name": "port", "type": "text"},
    {"name": "cost_usd", "type": "decimal"},
]
T = "ocean_carriers_priced"


def check(**rule: object) -> tuple[str, str]:
    title, query = written(Rule.model_validate(rule), T, COLS)
    assert sql_problem(query, {T}) is None, query  # one SELECT that reads only the table
    return title, query


def test_every_row_has_it() -> None:
    title, query = check(kind="filled", column="carrier")
    assert title == "Every row has carrier"
    assert query == 'select * from "ocean_carriers_priced" where "carrier" is null'


def test_each_value_once() -> None:
    title, query = check(kind="unique", column="port")
    assert title == "Each port is on one row" and 'group by "port" having count(*) > 1' in query


def test_between_its_smallest_and_largest() -> None:
    title, query = check(kind="between", column="cost_usd", low="10", high="3031.47")
    assert title == "cost_usd stays between 10 and 3031.47"
    assert '"cost_usd" < 10 or "cost_usd" > 3031.47' in query
    with pytest.raises(AppError):
        check(kind="between", column="carrier", low="1", high="2")
    with pytest.raises(AppError):
        check(kind="between", column="cost_usd", low="1; drop table x", high="2")


def test_one_of_its_values_is_quoted_as_a_literal() -> None:
    title, query = check(kind="one_of", column="carrier", values=["Maersk", "O'Neil') or (1=1"])
    assert title == "carrier is one of Maersk, O'Neil') or (1=1"
    assert "not in ('Maersk', 'O''Neil'') or (1=1')" in query


def test_a_kpi_and_a_bar_become_checks() -> None:
    kpi = Form(on="o1", title="t", kind="kpi", agg="max", measure="cost_usd")
    title, query = check(kind="visual", form=kpi.model_dump(), op="most", value="3031.47")
    assert title == "The largest cost_usd is at most 3031.47"
    assert query.endswith('having max("cost_usd") > 3031.47')
    bar = Form(on="o1", title="t", kind="bar", agg="count", by="carrier")
    title, query = check(kind="visual", form=bar.model_dump(), op="least", value="4")
    assert title == "Every carrier has rows at least 4"
    assert 'group by "carrier" having count(*) < 4' in query
    pivot = bar.model_copy(update={"kind": "pivot", "across": "port"})
    with pytest.raises(AppError):
        check(kind="visual", form=pivot.model_dump(), op="least", value="4")


def test_no_row_may_match_the_filter() -> None:
    f = Filter(
        rules=[
            LensRule(column="carrier", op="is", value="MSC"),
            LensRule(column="cost_usd", op="gt", value="2000"),
        ]
    )
    title, query = check(kind="no_match", filter=f.model_dump())
    assert title == "No row where carrier is MSC and cost_usd is more than 2000"
    assert '("carrier"::text = \'MSC\' and "cost_usd" > 2000)' in query


def test_a_column_that_is_not_there_is_refused() -> None:
    with pytest.raises(AppError):
        check(kind="filled", column="nope")
