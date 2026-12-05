# The note API end to end: start an ask, poll the state, refuse a second ask, read a build mid way.
import time
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db, settings
from api.agent import store
from api.agent.ask import replay
from api.main import app
from api.notes import store as notes
from api.notes.schema import Note
from api.runs import store as runs
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import note_args, turn, use

pytestmark = pytest.mark.usefixtures("database")
NOTE = "zz_route"


@pytest.fixture
def client(workspace: list[Table], monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    yield session


def wait_until_idle(client: TestClient) -> dict[str, Any]:
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        body: dict[str, Any] = client.get(f"/api/notes/{NOTE}").json()
        if body["busy"] is None:
            return body
        time.sleep(1)
    raise AssertionError("The ask did not finish")


def test_an_ask_builds_a_note_that_the_state_then_shows(
    client: TestClient, workspace: list[Table]
) -> None:
    replay.scripted.load(
        [turn(use("save_note", note_args(workspace))), turn({"type": "text", "text": "Built."})]
    )
    started = client.post(f"/api/notes/{NOTE}/asks", json={"text": "Big orders with city"})
    assert started.status_code == 200 and started.json()["ask_id"] > 0
    state = wait_until_idle(client)
    assert state["version"] == 1 and state["draft"] is None and state["stale"] is False
    assert state["can_undo"] is False
    note = state["note"]
    assert note["status"] == "current" and note["title"] == "Big orders"
    assert [s["run"]["rows"] for s in note["steps"]] == [3, 2]
    assert [s["run"]["state"] for s in note["steps"]] == ["ran", "ran"]
    assert note["outputs"][0]["run"]["rows"] == 2
    assert [i["used"] for i in note["inputs"] if i["table"].startswith("zz_runner")] == [True, True]
    assert [(c["text"], c["reply"], c["status"]) for c in state["chat"]] == [
        ("Big orders with city", "Built.", "done")
    ]
    assert state["chat"][0]["result"]["changed"] is True


def test_a_build_in_progress_shows_on_a_reload_and_a_second_ask_is_refused(
    client: TestClient, workspace: list[Table]
) -> None:
    note = Note.model_validate(note_args(workspace))
    with db.connection() as conn:
        ask_id = store.create(conn, NOTE, "Build it", [], "replay", "test")
        version = notes.create_version(conn, NOTE, note, ask_id)
        runs.create_run(
            conn,
            NOTE,
            version,
            {},
            [("s1", "big", [workspace[0].table]), ("s2", "with_city", ["big"])],
            [],
        )
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["busy"] == {"ask_id": ask_id, "text": "Build it", "status": "Running step 1 of 2"}
    assert state["note"]["status"] == "building"
    assert [s["run"]["state"] for s in state["note"]["steps"]] == ["planned", "planned"]
    assert state["version"] == version
    again = client.post(f"/api/notes/{NOTE}/asks", json={"text": "Another"})
    assert again.status_code == 409 and again.json()["error"]["code"] == "busy"


def test_an_unknown_note_and_an_empty_ask_are_refused(client: TestClient) -> None:
    missing = client.get("/api/notes/other")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "not_found"
    assert client.post(f"/api/notes/{NOTE}/asks", json={"text": "   "}).status_code == 422
    assert client.post("/api/notes/other/asks", json={"text": "hi"}).status_code == 404


def test_with_no_note_yet_the_state_is_empty(client: TestClient) -> None:
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["note"] is None and state["version"] is None and state["busy"] is None
    assert state["chat"] == [] and state["can_undo"] is False


def test_the_log_of_an_ask_is_a_page_behind_the_passphrase(
    client: TestClient, workspace: list[Table]
) -> None:
    replay.scripted.load(
        [turn(use("save_note", note_args(workspace))), turn({"type": "text", "text": "Built."})]
    )
    ask_id = client.post(f"/api/notes/{NOTE}/asks", json={"text": "Big orders"}).json()["ask_id"]
    wait_until_idle(client)
    page = client.get(f"/debug/asks/{ask_id}")
    assert page.status_code == 200 and "text/html" in page.headers["content-type"]
    assert "Tool save_note" in page.text and "Big orders" in page.text
    assert client.get("/debug/asks/999999999").status_code == 404
    assert TestClient(app).get(f"/debug/asks/{ask_id}").status_code == 401
