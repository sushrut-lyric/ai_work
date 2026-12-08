# A change as a draft, over HTTP: it runs beside the current version, then Accept, Reject or Undo.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db, settings
from api.agent.ask import replay
from api.main import app
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import change_args, note_args, turn, use
from api.tests.agent.test_routes import NOTE, wait_until_idle

pytestmark = pytest.mark.usefixtures("database")
OSLO = "select b.id, c.city from big b join {t} c using (customer) where c.city = 'Oslo'"


@pytest.fixture
def client(workspace: list[Table], monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    return session


TEXT_OK = {"type": "text", "text": "ok"}


def say(
    client: TestClient, call: dict[str, Any], attached: list[Any] | None = None
) -> dict[str, Any]:
    replay.scripted.load([turn(call), turn(TEXT_OK)])
    client.post(f"/api/notes/{NOTE}/asks", json={"text": "go", "attached": attached or []})
    return wait_until_idle(client)


def build_then_change(client: TestClient, tables: list[Table]) -> dict[str, Any]:
    say(client, use("save_note", note_args(tables)))
    return say(client, use("change_note", change_args(tables, OSLO.format(t=tables[1].table))))


def runs_of(note_id: str) -> int:
    with db.connection() as conn:
        found = conn.execute("select count(*) from app.runs where note_id = %s", (note_id,))
        row = found.fetchone()
    assert row is not None
    return int(row[0])


def test_a_change_is_a_draft_and_the_current_version_is_unchanged(
    client: TestClient, workspace: list[Table]
) -> None:
    state = build_then_change(client, workspace)
    assert state["version"] == 1 and state["can_undo"] is False
    assert [s["run"]["rows"] for s in state["note"]["steps"]] == [3, 2]
    draft = state["draft"]
    assert draft["status"] == "draft" and draft["counts"]["modified"] == 1
    s2 = draft["steps"][1]
    assert s2["mark"] == "modified" and s2["run"]["rows"] == 1 and s2["was"]["rows"] == 2
    assert draft["outputs"][0]["was"] == {"rows": 2}
    assert client.get(f"/api/notes/{NOTE}/rows/s2").json()["total"] == 1  # the draft's rows
    assert state["chat"][-1]["draft"] == "draft"


def test_reject_leaves_everything_as_it_was(client: TestClient, workspace: list[Table]) -> None:
    build_then_change(client, workspace)
    assert client.post(f"/api/notes/{NOTE}/draft/reject").json() == {"version": 2}
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["draft"] is None and state["version"] == 1
    assert [s["run"]["rows"] for s in state["note"]["steps"]] == [3, 2]
    assert client.get(f"/api/notes/{NOTE}/rows/s2").json()["total"] == 2
    assert state["chat"][-1]["draft"] == "rejected"
    assert client.post(f"/api/notes/{NOTE}/draft/reject").status_code == 404


def test_accept_runs_nothing_and_undo_goes_back(client: TestClient, workspace: list[Table]) -> None:
    build_then_change(client, workspace)
    before = runs_of(NOTE)
    assert client.post(f"/api/notes/{NOTE}/draft/accept").json() == {"version": 2}
    state = client.get(f"/api/notes/{NOTE}").json()
    assert runs_of(NOTE) == before
    assert state["version"] == 2 and state["draft"] is None and state["can_undo"] is True
    assert state["note"]["steps"][1]["run"]["rows"] == 1 and state["chat"][-1]["draft"] == "current"
    assert client.post(f"/api/notes/{NOTE}/undo").json() == {"version": 1}
    assert client.get(f"/api/notes/{NOTE}/rows/s2").json()["total"] == 2


def test_a_second_change_replaces_the_draft(client: TestClient, workspace: list[Table]) -> None:
    build_then_change(client, workspace)
    rome = OSLO.format(t=workspace[1].table).replace("Oslo", "Rome")
    state = say(client, use("change_note", change_args(workspace, rome)))
    assert state["draft"]["steps"][1]["run"]["rows"] == 1
    assert [m["draft"] for m in state["chat"][-2:]] == ["replaced", "draft"]
    with db.connection() as conn:
        found = conn.execute(
            "select count(*) from app.versions where note_id = %s and status = 'draft'", (NOTE,)
        ).fetchone()
    assert found is not None and found[0] == 1


def test_undo_is_refused_while_a_draft_waits(client: TestClient, workspace: list[Table]) -> None:
    build_then_change(client, workspace)
    refused = client.post(f"/api/notes/{NOTE}/undo")
    assert refused.status_code == 409 and "draft" in refused.json()["error"]["message"]


def test_what_was_attached_reaches_the_model(client: TestClient, workspace: list[Table]) -> None:
    say(client, use("save_note", note_args(workspace)))
    item = {"key": "s2", "type": "step", "id": "s2", "label": "Step: x"}
    group = {"key": "g1", "type": "group", "id": "g1", "label": "Group: x"}
    state = say(client, use("run_query", {"sql": "select 1"}), [item, group])
    context = replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '"attached":[{"type":"step","id":"s2"' in context and "join" in context
    assert '{"type":"group","id":"g1","name":' in context and '"steps":[{"id":"s1"' in context
    assert state["chat"][-1]["attached"] == [item, group]


def test_fewer_steps_reaches_the_model_and_more_is_the_default(
    client: TestClient, workspace: list[Table]
) -> None:
    replay.scripted.load([turn(use("save_note", note_args(workspace))), turn(TEXT_OK)])
    client.post(f"/api/notes/{NOTE}/asks", json={"text": "go", "steps": "fewest"})
    wait_until_idle(client)
    assert '"steps":"fewest"' in replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    say(client, use("run_query", {"sql": "select 1"}))
    assert '"steps":"clear"' in replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    wrong = client.post(f"/api/notes/{NOTE}/asks", json={"text": "go", "steps": "most"})
    assert wrong.status_code == 422


def test_a_check_the_agent_adds_is_a_draft_and_runs_no_step(
    client: TestClient, workspace: list[Table]
) -> None:
    say(client, use("save_note", note_args(workspace)))
    before = runs_of(NOTE)
    sql = "select * from big where id is null"
    check = {"id": "c9", "title": "Every id is there", "on": "s1", "sql": sql}
    state = say(client, use("change_note", change_args(workspace, checks=[check])))
    assert state["version"] == 1 and state["draft"]["counts"]["added"] == 1
    assert all(s["run"]["state"] == "reused" for s in state["draft"]["steps"])
    assert state["chat"][-1]["draft"] == "draft" and runs_of(NOTE) == before + 1
