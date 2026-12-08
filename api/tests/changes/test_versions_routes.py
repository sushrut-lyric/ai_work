# Over HTTP: the list of versions, Make current with its run kept or gone, refusals, Undo after it.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db, settings
from api.agent import store
from api.changes import versions
from api.main import app
from api.runs import store as runs
from api.tables.schema import Table
from api.tests.agent.test_draft import OSLO
from api.tests.agent.test_routes import NOTE
from api.tests.agent.test_undo import build

pytestmark = pytest.mark.usefixtures("database")
ROME = "select b.id, c.city from big b join {t} c using (customer) where c.city = 'Rome'"
PARIS = b"customer,city\na,Oslo\nb,Paris\n"


@pytest.fixture
def client(workspace: list[Table], monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    return session


def three(client: TestClient, tables: list[Table]) -> None:
    """Version 1 all cities, 2 Oslo only, 3 Rome only. Only the last two runs keep tables."""
    build(client, tables)
    build(client, tables, second=OSLO.format(t=tables[1].table))
    build(client, tables, second=ROME.format(t=tables[1].table))


def state(client: TestClient) -> dict[str, Any]:
    found: dict[str, Any] = client.get(f"/api/notes/{NOTE}").json()
    return found


def rows_of_s2(client: TestClient) -> int:
    return int(state(client)["note"]["steps"][1]["run"]["rows"])


def run_count() -> int:
    with db.connection() as conn:
        return len(runs.runs_of(conn, NOTE))


def test_the_list_has_every_built_or_accepted_version(
    client: TestClient, workspace: list[Table]
) -> None:
    three(client, workspace)
    listed = client.get(f"/api/notes/{NOTE}/versions").json()
    assert [(v["n"], v["current"], v["ask"]) for v in listed] == [
        (3, True, "build"),
        (2, False, "build"),
        (1, False, "build"),
    ]
    assert listed[0]["changed"] == {"added": 0, "modified": 1, "removed": 0}


def test_the_version_before_is_a_pointer_and_undo_goes_back(  # no new run: a pointer
    client: TestClient, workspace: list[Table]
) -> None:
    three(client, workspace)
    before = run_count()
    made = client.post(f"/api/notes/{NOTE}/versions/2/current").json()
    assert (made["ok"], made["version"], made["was"], made["ran"]) == (True, 2, 3, 0)
    assert run_count() == before and rows_of_s2(client) == 1
    assert state(client)["chat"][-1]["text"] == "Make version 2 current"
    assert client.post(f"/api/notes/{NOTE}/undo").json() == {"version": 3}
    assert [v["n"] for v in client.get(f"/api/notes/{NOTE}/versions").json()] == [3, 2, 1]


def test_an_old_version_runs_first_copying_what_did_not_change(
    client: TestClient, workspace: list[Table]
) -> None:
    three(client, workspace)
    made = client.post(f"/api/notes/{NOTE}/versions/1/current").json()
    assert made["ok"] and (made["ran"], made["reused"]) == (1, 1)  # s1 copied, s2 ran
    now = state(client)
    assert now["version"] == 1 and rows_of_s2(client) == 2
    assert now["can_undo"] is True
    assert client.post(f"/api/notes/{NOTE}/undo").json() == {"version": 3}
    build(client, workspace, second=OSLO.format(t=workspace[1].table))
    assert state(client)["version"] == 4  # a number is never reused


def test_a_version_whose_input_changed_runs_first(
    client: TestClient, workspace: list[Table]
) -> None:
    build(client, workspace)
    build(client, workspace, second=OSLO.format(t=workspace[1].table))
    sent = client.post(
        f"/api/notes/{NOTE}/tables", files=[("files", ("zz runner customers.csv", PARIS))]
    )
    assert sent.status_code == 200
    made = client.post(f"/api/notes/{NOTE}/versions/1/current").json()
    assert made["ok"] and made["ran"] + made["reused"] == 2 and made["ran"] >= 1


def test_refused_when_a_table_is_gone_or_the_note_is_busy(
    client: TestClient, workspace: list[Table], monkeypatch: pytest.MonkeyPatch
) -> None:
    three(client, workspace)
    monkeypatch.setattr(versions, "missing", lambda *_: ["zz gone"])
    refused = client.post(f"/api/notes/{NOTE}/versions/1/current")
    assert refused.json()["error"]["code"] == "table_missing"
    assert "zz gone" in refused.json()["error"]["message"] and state(client)["version"] == 3
    assert client.post(f"/api/notes/{NOTE}/versions/3/current").status_code == 404
    assert client.post(f"/api/notes/{NOTE}/versions/9/current").status_code == 404
    with db.connection() as conn:
        store.create(conn, NOTE, "busy", [], "replay", "test")
    assert client.post(f"/api/notes/{NOTE}/versions/2/current").status_code == 409
