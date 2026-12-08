# Over HTTP: visuals added, drawn on the run the page shows, refused, removed. No version moves.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db
from api.tables.schema import Table
from api.tests.agent.test_routes import NOTE
from api.tests.compare.test_rerun import built, client  # noqa: F401
from api.visuals import store

pytestmark = pytest.mark.usefixtures("database")


def put(client: TestClient, **form: Any) -> Any:  # noqa: F811
    return client.put(f"/api/notes/{NOTE}/visuals", json={"title": "t", **form})


def test_a_bar_and_a_kpi_are_drawn_and_make_no_version(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    bar = put(client, on="o1", kind="bar", agg="count", by="city").json()
    assert bar["id"] == "v1"
    orders = workspace[0].id
    drawn = put(client, on=orders, kind="kpi", agg="sum", measure="amount").json()["visuals"]
    # a sum is a decimal, sent as written
    assert [v["rows"] for v in drawn] == [[["Oslo", 1], ["Rome", 1]], [["100"]]]
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["version"] == 1 and state["draft"] is None


def test_a_form_the_table_cannot_draw_is_refused_with_why(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    refused = put(client, on="o1", kind="bar", agg="sum", measure="city", by="id")
    assert refused.status_code == 400
    assert "not a number column" in refused.json()["error"]["message"]
    assert client.get(f"/api/notes/{NOTE}/visuals").json() == []


def test_a_visual_whose_column_is_gone_says_so(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    with db.connection() as conn:
        form = {"id": "v1", "on": "o1", "title": "t", "kind": "bar", "agg": "count"}
        store.set_visuals(conn, NOTE, [{**form, "measure": None, "by": "ship", "across": None}])
    drawn = client.get(f"/api/notes/{NOTE}/visuals").json()
    assert drawn[0]["ok"] is False and "not a column" in drawn[0]["why"]


def test_removing_gives_back_the_form_for_undo(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    put(client, on="o1", kind="bar", agg="count", by="city")
    gone = client.delete(f"/api/notes/{NOTE}/visuals/v1").json()
    assert gone["removed"]["by"] == "city" and gone["visuals"] == []
    assert client.delete(f"/api/notes/{NOTE}/visuals/v1").status_code == 404


def test_a_visual_is_renamed_and_nothing_runs(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    put(client, on="o1", kind="bar", agg="count", by="city")
    sent = client.patch(f"/api/notes/{NOTE}/visuals/v1", json={"title": "Orders by city"}).json()
    assert sent["was"] == "t" and sent["visuals"][0]["title"] == "Orders by city"
    assert client.get(f"/api/notes/{NOTE}").json()["version"] == 1
    gone = client.patch(f"/api/notes/{NOTE}/visuals/v9", json={"title": "x"})
    assert gone.status_code == 404


def test_a_preview_draws_the_form_and_keeps_nothing(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    form = {"on": "o1", "title": "t", "kind": "bar", "agg": "count", "by": "city"}
    drawn = client.post(f"/api/notes/{NOTE}/visuals/preview", json=form).json()
    assert drawn["ok"] is True and drawn["rows"] == [["Oslo", 1], ["Rome", 1]]
    bad = client.post(f"/api/notes/{NOTE}/visuals/preview", json=form | {"by": "nope"}).json()
    assert bad["ok"] is False and bad["why"]
    assert client.get(f"/api/notes/{NOTE}/visuals").json() == []
