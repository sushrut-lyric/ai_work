# The lens, with no database: the SQL it writes, and what it refuses.
import pytest
from psycopg import sql

from api.errors import AppError
from api.tables import lens as lenses

COLUMNS = [{"name": "carrier", "type": "text"}, {"name": "cost_usd", "type": "decimal"}]


def text(c: sql.Composable) -> str:
    """The SQL as a string, without a connection: identifiers quoted as Postgres would."""
    return c.as_string(None)


def where(rules: list[dict[str, str]], any: bool = False) -> tuple[str, list[str]]:
    f = lenses.Filter(any=any, rules=[lenses.Rule.model_validate(r) for r in rules])
    found, params = lenses.where_of(f, COLUMNS)
    return text(found), params


def test_each_op_is_written_with_its_value_as_a_parameter() -> None:
    found, params = where(
        [
            {"column": "carrier", "op": "is", "value": "Maersk"},
            {"column": "carrier", "op": "has", "value": "50%_off"},
            {"column": "cost_usd", "op": "gt", "value": "2000"},
            {"column": "cost_usd", "op": "blank"},
        ]
    )
    assert found == (
        '("carrier"::text = %s and "carrier"::text ilike %s and "cost_usd" > %s::numeric'
        ' and "cost_usd" is null)'
    )
    assert params == ["Maersk", "%50\\%\\_off%", "2000"]


def test_a_number_column_is_compared_as_a_number() -> None:
    found, params = where([{"column": "cost_usd", "op": "is", "value": "2128.8"}])
    assert found == '("cost_usd" = %s::numeric)' and params == ["2128.8"]


def test_any_joins_the_rules_with_or_and_no_rule_is_true() -> None:
    found, _ = where([{"column": "carrier", "op": "not", "value": "ONE"}] * 2, any=True)
    assert " or " in found
    assert where([]) == ("true", [])


def test_the_sort_puts_empty_values_last() -> None:
    sorts = [lenses.Sort(column="cost_usd", dir="desc"), lenses.Sort(column="carrier")]
    found = text(lenses.order_of(sorts, COLUMNS))
    assert found == ' order by "cost_usd" desc nulls last, "carrier" asc nulls last'


@pytest.mark.parametrize(
    "rule",
    [
        {"column": "nope", "op": "is", "value": "x"},
        {"column": "carrier", "op": "gt", "value": "1"},
        {"column": "cost_usd", "op": "lt", "value": "cheap"},
    ],
)
def test_an_unknown_column_or_more_on_text_is_refused(rule: dict[str, str]) -> None:
    with pytest.raises(AppError) as refused:
        where([rule])
    assert refused.value.code == "invalid_lens"


def test_the_query_string_is_read_and_a_bad_one_refused() -> None:
    found = lenses.from_query(
        "cost_usd:desc,carrier", '[{"column":"carrier","op":"is","value":"ONE"}]', True
    )
    assert [(s.column, s.dir) for s in found.sort] == [("cost_usd", "desc"), ("carrier", "asc")]
    assert found.filter.any and found.filter.rules[0].value == "ONE"
    for bad in ('[{"column":"c","op":"like"}]', "not json"):
        with pytest.raises(AppError):
            lenses.from_query(None, bad, False)
    with pytest.raises(AppError):
        lenses.from_query("carrier:sideways", None, False)


def test_a_download_names_only_columns_the_table_has() -> None:
    relation = sql.Identifier("raw", "t")
    query, _ = lenses.select_of(relation, COLUMNS, lenses.Lens(), None, ["cost_usd"])
    assert text(query) == 'select "cost_usd"::text from "raw"."t" where true'
    with pytest.raises(AppError):
        lenses.select_of(relation, COLUMNS, lenses.Lens(), None, ["secret"])
