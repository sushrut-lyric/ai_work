# Back to the previous version: the page reads the older note again, nothing is rebuilt.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db, settings
from api.agent import store
from api.agent.ask import replay
from api.main import app
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import change_args, note_args, turn, use
from api.tests.agent.test_routes import NOTE, wait_until_idle

pytestmark = pytest.mark.usefixtures("database")


def build(client: TestClient, tables: list[Table], second: str | None = None) -> None:
    """The first build, or a change that is accepted at once: every agent change is a draft."""
    built = client.get(f"/api/notes/{NOTE}").json()["note"] is not None
    call = (
        use("change_note", change_args(tables, second))
        if built
        else use("save_note", note_args(tables, second))
    )
    script: list[dict[str, Any] | Exception] = [turn(call), turn({"type": "text", "text": "ok"})]
    replay.scripted.load(script)
    client.post(f"/api/notes/{NOTE}/asks", json={"text": "build"})
    wait_until_idle(client)
    if built:
        assert client.post(f"/api/notes/{NOTE}/draft/accept").status_code == 200


@pytest.fixture
def client(workspace: list[Table], monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    return session


def test_there_is_nothing_to_go_back_to_after_the_first_version(
    client: TestClient, workspace: list[Table]
) -> None:
    build(client, workspace)
    assert client.get(f"/api/notes/{NOTE}").json()["can_undo"] is False
    refused = client.post(f"/api/notes/{NOTE}/undo")
    assert refused.status_code == 404 and "earlier version" in refused.json()["error"]["message"]


def test_undo_makes_the_previous_version_current_and_its_rows_come_back(
    client: TestClient, workspace: list[Table]
) -> None:
    build(client, workspace)
    build(
        client,
        workspace,
        second="select b.id, c.city from big b join "
        f"{workspace[1].table} c using (customer) where c.city = 'Oslo'",
    )
    after = client.get(f"/api/notes/{NOTE}").json()
    assert after["version"] == 2 and after["can_undo"] is True
    assert after["note"]["steps"][1]["run"]["rows"] == 1
    assert client.post(f"/api/notes/{NOTE}/undo").json() == {"version": 1}
    back = client.get(f"/api/notes/{NOTE}").json()
    assert back["version"] == 1 and back["can_undo"] is False
    assert [s["run"]["rows"] for s in back["note"]["steps"]] == [3, 2]
    assert client.get(f"/api/notes/{NOTE}/rows/s2").json()["total"] == 2
    build(client, workspace)
    assert client.get(f"/api/notes/{NOTE}").json()["version"] == 3


def test_undo_is_refused_while_the_agent_works(client: TestClient, workspace: list[Table]) -> None:
    build(client, workspace)
    build(
        client,
        workspace,
        second="select b.id, c.city from big b join "
        f"{workspace[1].table} c using (customer) where c.city = 'Oslo'",
    )
    with db.connection() as conn:
        store.create(conn, NOTE, "busy", [], "replay", "test")
    refused = client.post(f"/api/notes/{NOTE}/undo")
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "busy"
