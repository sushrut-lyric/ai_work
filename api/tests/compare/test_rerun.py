# Over HTTP: a draft compared with now, and a table replaced, the note out of date, Run, what moved.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import settings
from api.main import app
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import change_args, note_args, use
from api.tests.agent.test_draft import OSLO, say
from api.tests.agent.test_routes import NOTE

pytestmark = pytest.mark.usefixtures("database")
CUSTOMERS = "zz runner customers.csv"
PARIS = b"customer,city\na,Oslo\nb,Paris\n"  # b moved: one row of the output changes
SAME = "select b.id, c.city from big b join {t} c on c.customer = b.customer"


@pytest.fixture
def client(workspace: list[Table], monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    return session


def built(client: TestClient, tables: list[Table]) -> dict[str, Any]:
    return say(client, use("save_note", note_args(tables)))


def replace(client: TestClient, data: bytes) -> dict[str, Any]:
    sent = client.post(f"/api/notes/{NOTE}/tables", files=[("files", (CUSTOMERS, data))]).json()
    assert len(sent) == 1
    result: dict[str, Any] = sent[0]
    return result


def test_a_draft_that_keeps_the_rows_says_same(client: TestClient, workspace: list[Table]) -> None:
    built(client, workspace)
    state = say(
        client, use("change_note", change_args(workspace, SAME.format(t=workspace[1].table)))
    )
    compare = state["draft"]["outputs"][0]["compare"]
    assert compare["with"] == "now" and compare["same"] is True and compare["rows_after"] == 2


def test_a_draft_that_drops_a_row_says_which_side_has_it(
    client: TestClient, workspace: list[Table]
) -> None:
    built(client, workspace)
    state = say(
        client, use("change_note", change_args(workspace, OSLO.format(t=workspace[1].table)))
    )
    compare = state["draft"]["outputs"][0]["compare"]
    assert (compare["only_before"], compare["only_after"], compare["same"]) == (1, 0, False)
    gone = client.get(f"/api/notes/{NOTE}/compare/o1?side=before").json()
    assert gone["total"] == 1 and gone["rows"] == [["3", "Rome"]]
    assert client.post(f"/api/notes/{NOTE}/run").status_code == 409  # off while the draft waits


def test_a_replaced_table_marks_the_note_and_run_says_what_moved(
    client: TestClient, workspace: list[Table]
) -> None:
    built(client, workspace)
    sent = replace(client, PARIS)
    assert sent["ok"] is True and sent["replaced"] is True
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["stale"] == [workspace[1].id]
    assert state["note"]["outputs"][0]["compare"] is None  # nothing runs until Run

    ran = client.post(f"/api/notes/{NOTE}/run")
    assert ran.status_code == 200, ran.text
    result = ran.json()
    assert (result["ok"], result["ran"], result["reused"]) == (True, 1, 1)
    assert [(x["kind"], x["id"]) for x in result["moved"]] == [("output", "o1")]

    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["stale"] is None and state["version"] == 1
    note = state["note"]
    assert [s["run"]["state"] for s in note["steps"]] == ["reused", "ran"]
    compare = note["outputs"][0]["compare"]
    assert compare["with"] == "the last run"
    assert (compare["only_before"], compare["only_after"]) == (1, 1)
    assert note["steps"][1]["was"] == {"rows": 2}
    assert state["chat"][-1]["text"] == "Run" and state["chat"][-1]["result"]["kind"] == "ran"
    new = client.get(f"/api/notes/{NOTE}/compare/o1?side=after").json()
    assert new["rows"] == [["3", "Paris"]]


def test_a_replaced_table_with_other_columns_fails_on_run_and_names_the_step(
    client: TestClient, workspace: list[Table]
) -> None:
    built(client, workspace)
    assert replace(client, b"customer,town\na,Oslo\nb,Rome\n")["ok"] is True
    result = client.post(f"/api/notes/{NOTE}/run").json()
    assert result["ok"] is False and str(result["reason"]).startswith("s2:")
    state = client.get(f"/api/notes/{NOTE}").json()
    assert state["stale"] == [workspace[1].id]  # the last good run is still the one shown
    assert [s["run"]["rows"] for s in state["note"]["steps"]] == [3, 2]
    assert state["chat"][-1]["status"] == "failed"
