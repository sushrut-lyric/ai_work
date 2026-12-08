# What a builder does without the agent, end to end: plan first, rename, remove a check, notes.
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db
from api.agent.ask import replay
from api.main import app
from api.notes import store as notes
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import note_args, turn, use
from api.tests.agent.test_routes import NOTE, wait_until_idle

pytestmark = pytest.mark.usefixtures("database")
CHECK = {
    "id": "c1",
    "on": "s2",
    "title": "Every order has a city",
    "sql": "select * from with_city where city is null",
}


@pytest.fixture
def client(workspace: list[Table]) -> Iterator[TestClient]:
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    yield session


def build(client: TestClient, workspace: list[Table], plan_first: bool = False) -> dict[str, Any]:
    replay.scripted.load(
        [
            turn(use("save_note", note_args(workspace, checks=[CHECK]))),
            turn({"type": "text", "text": "Done."}),
        ]
    )
    body = {"text": "Big orders with city", "plan_first": plan_first}
    assert client.post(f"/api/notes/{NOTE}/asks", json=body).status_code == 200
    return wait_until_idle(client)


def test_plan_first_keeps_a_plan_that_runs_nothing_until_it_is_built(
    client: TestClient, workspace: list[Table]
) -> None:
    state = build(client, workspace, plan_first=True)
    plan = state["note"]
    assert plan["status"] == "plan" and state["chat"][0]["result"]["plan"] is True
    assert [s["run"]["state"] for s in plan["steps"]] == ["planned", "planned"]
    assert [s["run"]["rows"] for s in plan["steps"]] == [None, None]
    assert plan["steps"][1]["reads"] == ["s1", workspace[1].id]  # lines drawn from the SQL
    built = client.post(f"/api/notes/{NOTE}/plan/build")
    assert built.status_code == 200
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["note"]["status"] == "current" and state["version"] == built.json()["version"]
    assert [s["run"]["rows"] for s in state["note"]["steps"]] == [3, 2]


def test_a_discarded_plan_leaves_the_note_empty(client: TestClient, workspace: list[Table]) -> None:
    build(client, workspace, plan_first=True)
    assert client.post(f"/api/notes/{NOTE}/plan/discard").status_code == 200
    assert client.get(f"/api/notes/{NOTE}").json()["note"] is None
    assert client.post(f"/api/notes/{NOTE}/plan/build").status_code == 404


def test_a_rename_makes_no_version_and_leaves_the_rows(
    client: TestClient, workspace: list[Table]
) -> None:
    before = build(client, workspace)
    for element, name in (("note", "Orders that matter"), ("g1", "Orders"), ("s1", "Keep big")):
        answer = client.patch(f"/api/notes/{NOTE}/names", json={"id": element, "name": name})
        assert answer.status_code == 200, answer.text
    assert answer.json() == {"was": "x"}
    after = client.get(f"/api/notes/{NOTE}").json()
    assert after["version"] == before["version"]
    assert after["note"]["title"] == "Orders that matter"
    assert after["note"]["groups"][0]["name"] == "Orders"
    assert after["note"]["steps"][0]["title"] == "Keep big"
    rows = [s["run"]["rows"] for s in after["note"]["steps"]]
    assert rows == [s["run"]["rows"] for s in before["note"]["steps"]]
    table = client.patch(f"/api/notes/{NOTE}/names", json={"id": workspace[0].id, "name": "t"})
    assert table.status_code == 400


def test_removing_a_check_makes_a_version_where_no_step_runs_and_undo_brings_it_back(
    client: TestClient, workspace: list[Table]
) -> None:
    before = build(client, workspace)
    gone = client.delete(f"/api/notes/{NOTE}/checks/c1")
    assert gone.status_code == 200, gone.text
    assert gone.json()["version"] == before["version"] + 1
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["note"]["checks"] == [] and state["draft"] is None
    assert [s["run"]["state"] for s in state["note"]["steps"]] == ["reused", "reused"]
    assert client.post(f"/api/notes/{NOTE}/undo").json() == {"version": before["version"]}
    back = client.get(f"/api/notes/{NOTE}").json()
    assert [c["id"] for c in back["note"]["checks"]] == ["c1"]
    assert client.delete(f"/api/notes/{NOTE}/checks/c9").status_code == 404


def test_a_table_a_version_reads_names_that_version_when_it_cannot_be_deleted(
    client: TestClient, workspace: list[Table]
) -> None:
    build(client, workspace)
    refused = client.delete(f"/api/notes/{NOTE}/tables/{workspace[0].id}")
    assert refused.status_code == 409
    assert "Version 1 reads this table" in refused.json()["error"]["message"]


def test_a_new_note_keeps_its_own_state_and_can_be_deleted(
    client: TestClient, workspace: list[Table]
) -> None:
    build(client, workspace)
    made = client.post("/api/notes").json()
    try:
        assert made["title"] == "Untitled transform"
        listed = {n["id"]: n["title"] for n in client.get("/api/notes").json()}
        assert listed[made["id"]] == "Untitled transform" and listed[NOTE] == "Big orders"
        fresh = client.get(f"/api/notes/{made['id']}").json()
        assert fresh["note"] is None and fresh["chat"] == []
        assert client.get(f"/api/notes/{NOTE}").json()["version"] == 1
    finally:
        assert client.delete(f"/api/notes/{made['id']}").status_code == 200
    with db.connection() as conn:
        assert not notes.exists(conn, made["id"])
    assert client.get(f"/api/notes/{made['id']}").status_code == 404


def test_an_empty_note_is_renamed_starts_with_no_tables_and_its_tables_go_with_it(
    client: TestClient, workspace: list[Table]
) -> None:
    made = client.post("/api/notes").json()["id"]
    try:
        assert client.get(f"/api/notes/{made}/tables").json() == []
        renamed = client.patch(f"/api/notes/{made}/names", json={"id": "note", "name": "Pantry"})
        assert renamed.json() == {"was": "Untitled transform"}
        assert client.get(f"/api/notes/{made}").json()["title"] == "Pantry"
        assert {n["id"]: n["title"] for n in client.get("/api/notes").json()}[made] == "Pantry"
        files = [("files", ("zz pantry.csv", b"a\n1\n"))]
        assert client.post(f"/api/notes/{made}/tables", files=files).json()[0]["ok"] is True
    finally:
        assert client.delete(f"/api/notes/{made}").status_code == 200
    with db.connection() as conn:
        assert conn.execute("select to_regnamespace(%s)", (f"raw_{made}",)).fetchone() == (None,)


def test_a_built_note_renamed_keeps_the_name_in_its_version_too(
    client: TestClient, workspace: list[Table]
) -> None:
    build(client, workspace)
    renamed = client.patch(f"/api/notes/{NOTE}/names", json={"id": "note", "name": "Orders"})
    assert renamed.json() == {"was": "Big orders"}
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["title"] == "Orders" and state["note"]["title"] == "Orders"


def test_clear_this_note_empties_it_and_keeps_its_name(
    client: TestClient, workspace: list[Table]
) -> None:
    build(client, workspace)
    client.patch(f"/api/notes/{NOTE}/names", json={"id": "note", "name": "Orders"})
    assert client.delete(f"/api/notes/{NOTE}/content").json() == {"ok": True}
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["note"] is None and state["chat"] == [] and state["version"] is None
    assert state["title"] == "Orders"
    assert client.get(f"/api/notes/{NOTE}/tables").json() == []
