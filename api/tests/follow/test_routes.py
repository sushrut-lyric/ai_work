# Over HTTP, on the test workspace: Left out and follow, each against a query written by hand.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import note_args, use
from api.tests.agent.test_draft import say
from api.tests.agent.test_routes import NOTE
from api.tests.compare.test_rerun import built, client  # noqa: F401

pytestmark = pytest.mark.usefixtures("database")
ORDERS, CUSTOMERS = "t_zz_runner_orders", "t_zz_runner_customers"
RAW_O, RAW_C = f"raw_{NOTE}.zz_runner_orders", f"raw_{NOTE}.zz_runner_customers"


def by_hand(query: str) -> list[list[str | None]]:
    """The raw tables, read the way the steps read them, every value as text."""
    with db.connection() as conn:
        return [list(r) for r in conn.execute(query).fetchall()]


def follow(
    client: TestClient,  # noqa: F811
    body: dict[str, Any],
) -> dict[str, Any]:
    sent = client.post(f"/api/notes/{NOTE}/follow", json=body)
    assert sent.status_code == 200, sent.text
    found: dict[str, Any] = sent.json()
    return found


def test_left_out_agrees_with_anti_joins_and_is_kept(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    s1 = client.get(f"/api/notes/{NOTE}/left-out/s1").json()
    assert s1[0]["from"] == ORDERS and s1[0]["on"] == ["id", "customer", "amount"]
    small = by_hand(f"select id::text, customer, amount::text from {RAW_O} where amount < 20")
    assert s1[0]["total"] == len(small) == 1 and s1[0]["rows"] == small
    s2 = {e["from"]: e for e in client.get(f"/api/notes/{NOTE}/left-out/o1").json()}
    lost = by_hand(
        f"select o.id::text from {RAW_O} o where o.amount >= 20 and not exists "
        f"(select 1 from {RAW_C} c where c.customer = o.customer)"
    )
    assert s2["s1"]["on"] == ["id"] and s2["s1"]["rows"] == lost and s2["s1"]["total"] == 1
    unread = by_hand(
        f"select c.city from {RAW_C} c where not exists (select 1 from "
        f"{RAW_O} o where o.amount >= 20 and o.customer = c.customer)"
    )
    assert s2[CUSTOMERS]["on"] == ["city"] and s2[CUSTOMERS]["total"] == len(unread) == 0
    with db.connection() as conn:
        kept = conn.execute(
            "select s.step_id from app.run_steps s join app.runs r on r.id = s.run_id "
            "where r.note_id = %s and s.left_out is not null and s.carries is not null",
            (NOTE,),
        ).fetchall()
    assert sorted(k[0] for k in kept) == ["s1", "s2"]


def test_each_row_follows_back_to_the_rows_a_hand_query_finds(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    out = client.get(f"/api/notes/{NOTE}/rows/o1").json()
    big = client.get(f"/api/notes/{NOTE}/rows/s1").json()
    for row in out["rows"]:
        at = follow(client, {"from": "o1", "row": dict(zip(["id", "city"], row, strict=True))})[
            "at"
        ]
        assert at["s1"]["matched"] == ["id"] and at["s1"]["total"] == 1
        assert at[ORDERS]["rows"] == by_hand(
            f"select id::text, customer, amount::text from {RAW_O} where id = {row[0]}"
        )
        assert at[CUSTOMERS]["rules"] == [{"column": "city", "op": "is", "value": row[1]}]
        assert at[CUSTOMERS]["rows"] == by_hand(
            f"select customer, city from {RAW_C} where city = '{row[1]}'"
        )
    for row in big["rows"]:
        at = follow(
            client, {"from": "s1", "row": dict(zip(["id", "customer", "amount"], row, strict=True))}
        )
        assert set(at["at"]) == {ORDERS} and at["at"][ORDERS]["total"] == 1


def test_a_filter_follows_back_and_a_lens_narrows_one_table(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    rome = {"rules": [{"column": "city", "op": "is", "value": "Rome"}]}
    at = follow(client, {"from": "o1", "filter": rome})["at"]
    assert (at["s1"]["total"], at[ORDERS]["total"], at[CUSTOMERS]["total"]) == (1, 1, 1)
    assert at[ORDERS]["rows"] == [["3", "b", "30"]]
    assert at[ORDERS]["rules"] == []  # the filter is on a column orders does not carry
    both = {"rules": [{"column": "id", "op": "gt", "value": "1"}]}
    at = follow(client, {"from": "o1", "filter": both})["at"]
    assert at[ORDERS]["total"] == 2 and at["s1"]["rules"][0]["column"] == "id"
    narrow = {"filter": {"rules": [{"column": "customer", "op": "is", "value": "b"}]}}
    one = follow(client, {"from": "o1", "filter": both, "table": ORDERS, "lens": narrow})
    assert one["total"] == 1 and one["rows"] == [["3", "b", "30"]]


def test_a_follow_needs_one_row_or_one_filter(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    assert client.post(f"/api/notes/{NOTE}/follow", json={"from": "o1"}).status_code == 400
    away = {"from": "s1", "row": {"id": "2"}, "table": CUSTOMERS}
    assert client.post(f"/api/notes/{NOTE}/follow", json=away).status_code == 404


def test_a_check_follows_back_by_its_keys_and_through_not_exists(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    """Big orders whose customer has no city: order 4, customer empty. Tied to s1 by the GROUP BY
    key, and to customers by the pair inside NOT EXISTS, where it has no match."""
    customers = workspace[1].table
    check = {
        "id": "c1",
        "on": "s1",
        "title": "Every big order has a customer with a city",
        "sql": f"select b.customer, count(*) as orders from big b where not exists "
        f"(select 1 from {customers} c where c.customer = b.customer) group by b.customer",
    }
    say(client, use("save_note", note_args(workspace, checks=[check])))
    rows = client.get(f"/api/notes/{NOTE}/rows/c1").json()
    assert rows["rows"] == [[None, "1"]]
    one = follow(client, {"from": "c1", "row": {"customer": None, "orders": "1"}})["at"]
    assert set(one) == {"s1", ORDERS, CUSTOMERS}
    assert one["s1"]["matched"] == ["customer"] and one["s1"]["total"] == 1
    assert one[ORDERS]["rows"] == by_hand(
        f"select id::text, customer, amount::text from {RAW_O} where customer is null"
    )
    assert one[CUSTOMERS]["matched"] == ["customer"] and one[CUSTOMERS]["total"] == 0
    every = follow(client, {"from": "c1", "all": True})["at"]
    assert every["s1"]["total"] == 1 and every[CUSTOMERS]["total"] == 0
    wrong = client.post(f"/api/notes/{NOTE}/follow", json={"from": "s1", "all": True})
    assert wrong.status_code == 400
