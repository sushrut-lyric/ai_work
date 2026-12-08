# A check from Explore over HTTP, on the test workspace: suggest, try, add, Undo, and the refusals.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.tables.schema import Table
from api.tests.agent.ask.test_loop import change_args, use
from api.tests.agent.test_draft import OSLO, say
from api.tests.agent.test_routes import NOTE
from api.tests.compare.test_rerun import built, client  # noqa: F401

pytestmark = pytest.mark.usefixtures("database")


def tried(client: TestClient, on: str, **rule: Any) -> Any:  # noqa: F811
    return client.post(f"/api/notes/{NOTE}/checks/try", json={"on": on, "rule": rule})


def test_a_column_suggests_checks_and_each_is_tried_before_add(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    offered = client.get(f"/api/notes/{NOTE}/checks/suggest?on=o1&column=city").json()
    assert [(o["title"], o["passed"]) for o in offered] == [
        ("Every row has city", True),
        ("Each city is on one row", True),
        ("city is one of Oslo, Rome", True),
    ]
    passes = tried(client, "o1", kind="filled", column="city").json()
    assert (passes["passed"], passes["rows"]) == (True, 0)
    fails = tried(client, "o1", kind="one_of", column="city", values=["Oslo"]).json()
    assert (fails["passed"], fails["rows"]) == (False, 1)
    assert client.get(f"/api/notes/{NOTE}").json()["version"] == 1  # a try keeps nothing


def test_add_is_a_version_at_once_with_nothing_run_and_undo_goes_back(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    orders = workspace[0].id
    body = {
        "on": orders,
        "rule": {"kind": "between", "column": "amount", "low": "20", "high": "40"},
    }
    added = client.post(f"/api/notes/{NOTE}/checks", json=body | {"title": "Amounts in range"})
    assert added.status_code == 200, added.text
    assert added.json() == {"version": 2, "id": "c1"}
    state = client.get(f"/api/notes/{NOTE}").json()
    check = state["note"]["checks"][0]
    assert check["on"] == orders and check["at"] == "s1"  # beside the first step that reads it
    assert check["run"]["state"] == "failed" and check["run"]["rows"] == 1  # order 1 is 10
    assert all(s["run"]["state"] == "reused" for s in state["note"]["steps"])
    again = client.post(f"/api/notes/{NOTE}/checks", json=body | {"title": "amounts in range"})
    assert again.status_code == 400 and "name" in again.json()["error"]["message"]
    client.post(f"/api/notes/{NOTE}/undo")
    assert client.get(f"/api/notes/{NOTE}").json()["note"]["checks"] == []


def test_undo_after_an_undo_and_a_new_change_goes_to_the_version_before_that_change(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    """Version 2 is undone, version 3 is made from 1: Undo goes to 1, not to the undone 2."""
    built(client, workspace)
    rule = {"kind": "filled", "column": "city"}
    for title in ("First", "Second"):
        made = client.post(
            f"/api/notes/{NOTE}/checks", json={"on": "o1", "rule": rule, "title": title}
        )
        assert made.status_code == 200, made.text
        back = client.post(f"/api/notes/{NOTE}/undo").json()
        assert back == {"version": 1}
    assert client.get(f"/api/notes/{NOTE}").json()["note"]["checks"] == []


def test_add_is_refused_before_a_build_and_while_a_draft_waits(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    body = {"on": "o1", "title": "x", "rule": {"kind": "filled", "column": "city"}}
    early = client.post(f"/api/notes/{NOTE}/checks", json=body)
    assert early.status_code in (400, 404)
    built(client, workspace)
    say(client, use("change_note", change_args(workspace, OSLO.format(t=workspace[1].table))))
    waiting = client.post(f"/api/notes/{NOTE}/checks", json=body)
    assert waiting.status_code == 409 and "draft" in waiting.json()["error"]["message"]
