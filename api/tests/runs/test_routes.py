# Rows of a step or an output, and the code of each output, read from a built note over HTTP.
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api import db, settings
from api.agent.ask import replay
from api.main import app
from api.runs import store as runs
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import a_check, note_args, turn, use
from api.tests.agent.test_routes import NOTE, wait_until_idle

pytestmark = pytest.mark.usefixtures("database")


CHECKS = [
    a_check("c1", "s1", "select * from big where customer is null"),
    a_check("c2", "o1", "select * from with_city where city is null"),
    a_check("c3", "s1", "select nope from big"),
]


@pytest.fixture
def built(workspace: list[Table], monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    yield from build(workspace, monkeypatch, [])


@pytest.fixture
def checked(workspace: list[Table], monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    yield from build(workspace, monkeypatch, CHECKS)


def build(
    workspace: list[Table], monkeypatch: pytest.MonkeyPatch, checks: list[dict[str, str]]
) -> Iterator[TestClient]:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    client = TestClient(app)
    assert client.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    script: list[dict[str, Any] | Exception] = [
        turn(use("save_note", note_args(workspace, checks=checks))),
        turn({"type": "text", "text": "Done."}),
    ]
    replay.scripted.load(script)
    client.post(f"/api/notes/{NOTE}/asks", json={"text": "Big orders with city"})
    wait_until_idle(client)
    yield client


def test_the_rows_of_a_step_come_with_the_total_and_the_column_types(built: TestClient) -> None:
    body: dict[str, Any] = built.get(f"/api/notes/{NOTE}/rows/s2").json()
    assert body["total"] == 2
    assert [c["name"] for c in body["columns"]] == ["id", "city"]
    assert sorted(body["rows"]) == [["2", "Oslo"], ["3", "Rome"]]


def test_the_rows_of_an_output_are_the_rows_of_its_step(built: TestClient) -> None:
    out = built.get(f"/api/notes/{NOTE}/rows/o1").json()
    assert out == built.get(f"/api/notes/{NOTE}/rows/s2").json()


def test_the_limit_cuts_the_rows_and_not_the_total(built: TestClient) -> None:
    body = built.get(f"/api/notes/{NOTE}/rows/s1?limit=1").json()
    assert body["total"] == 3 and len(body["rows"]) == 1


def test_an_element_with_no_rows_and_an_unknown_note_are_refused(built: TestClient) -> None:
    missing = built.get(f"/api/notes/{NOTE}/rows/s9")
    assert missing.status_code == 404 and "no rows" in missing.json()["error"]["message"]
    assert built.get("/api/notes/other/rows/s1").status_code == 404
    assert built.get("/api/notes/other/code").status_code == 404


def test_the_code_of_an_output_gives_the_rows_of_the_output(built: TestClient) -> None:
    found = built.get(f"/api/notes/{NOTE}/code").json()
    assert len(found) == 1 and found[0]["output"] == "o1" and found[0]["steps"] == 2
    assert found[0]["table"] == "with_city" and found[0]["text"].startswith("WITH big AS (")
    with db.connection() as conn:
        run_id = runs.run_of_current(conn, NOTE)
    assert run_id is not None
    query, step = found[0]["text"], "with_city"
    with db.as_runner(f"r_{run_id}") as conn:
        both = conn.execute(f"select count(*) from (({query}) except all select * from {step}) q")
        other = conn.execute(
            f"select count(*) from ((select * from {step}) except all ({query})) q"
        )
        assert both.fetchone() == (0,) and other.fetchone() == (0,)
    first = built.get(f"/api/notes/{NOTE}/rows/o1").json()["total"]
    assert first == 2


def test_before_any_note_there_is_nothing_to_read(
    workspace: list[Table], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    client = TestClient(app)
    client.post("/api/login", json={"passphrase": "test-passphrase"})
    assert client.get(f"/api/notes/{NOTE}/rows/s1").status_code == 404
    assert client.get(f"/api/notes/{NOTE}/code").status_code == 404


def test_the_rows_that_break_a_failed_check_come_with_the_runs_count(checked: TestClient) -> None:
    body: dict[str, Any] = checked.get(f"/api/notes/{NOTE}/rows/c1").json()
    assert body["total"] == 1
    assert [c["name"] for c in body["columns"]] == ["id", "customer", "amount"]
    assert body["rows"] == [["4", None, "40"]]


def test_a_passed_check_has_no_rows_that_break_it(checked: TestClient) -> None:
    body = checked.get(f"/api/notes/{NOTE}/rows/c2").json()
    assert body["total"] == 0 and body["rows"] == []


def test_a_check_that_could_not_run_says_why_and_the_note_is_still_built(
    checked: TestClient,
) -> None:
    refused = checked.get(f"/api/notes/{NOTE}/rows/c3")
    assert refused.status_code == 404 and "could not run" in refused.json()["error"]["message"]
    assert "nope" in refused.json()["error"]["message"]
    state = checked.get(f"/api/notes/{NOTE}").json()
    assert state["note"]["status"] == "current"
    states = {c["id"]: c["run"]["state"] for c in state["note"]["checks"]}
    assert states == {"c1": "failed", "c2": "passed", "c3": "error"}


def test_the_limit_cuts_the_rows_of_a_check_and_not_its_total(checked: TestClient) -> None:
    body = checked.get(f"/api/notes/{NOTE}/rows/c1?limit=1").json()
    assert body["total"] == 1 and len(body["rows"]) == 1
