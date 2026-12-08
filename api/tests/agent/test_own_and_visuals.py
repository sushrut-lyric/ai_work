# The agent replayed over HTTP: a pasted query built and proven, and a chart that makes no version.
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.agent.ask import replay
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import note_args, turn, use
from api.tests.agent.test_draft import say
from api.tests.agent.test_routes import NOTE, wait_until_idle
from api.tests.compare.test_rerun import client  # noqa: F401

pytestmark = pytest.mark.usefixtures("database")
# The same rows as the note of note_args, written as one query, as a builder would paste it
MINE = (
    "SELECT o.id, c.city\n  FROM {o} o\n  JOIN {c} c USING (customer)\n WHERE o.amount >= {least}"
)


def paste(client: TestClient, tables: list[Table], least: int) -> dict[str, Any]:  # noqa: F811
    query = MINE.format(o=tables[0].table, c=tables[1].table, least=least)
    sent = " ".join(query.split())  # the model sends it with its spaces collapsed
    replay.scripted.load(
        [
            turn(use("save_note", note_args(tables))),
            turn(use("compare_with_query", {"sql": sent, "output": "o1"}, "tu_2")),
            turn({"type": "text", "text": "Built from your query."}),
        ]
    )
    text = f"Here is my SQL:\n\n{query};"
    client.post(f"/api/notes/{NOTE}/asks", json={"text": text, "attached": []})
    state = wait_until_idle(client)
    result: dict[str, Any] = state["chat"][-1]["result"]
    return result


def test_a_pasted_query_is_built_and_proven_to_give_the_same_rows(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    own = paste(client, workspace, 20)["own"]
    assert (own["same"], own["rows_before"], own["rows_after"]) == (True, 2, 2)


def test_a_pasted_query_that_differs_is_said_with_its_counts(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    own = paste(client, workspace, 10)["own"]  # order 1 (a, Oslo) is only in the query
    assert (own["same"], own["only_before"], own["only_after"]) == (False, 1, 0)


def test_a_chart_is_added_and_the_version_stays(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    say(client, use("save_note", note_args(workspace)))
    bar = {"on": "o1", "title": "Rows by city", "kind": "bar", "agg": "count"}
    state = say(
        client,
        use("save_visuals", {"visuals": [bar | {"measure": "", "by": "city", "across": ""}]}),
    )
    assert state["version"] == 1 and state["draft"] is None
    result = state["chat"][-1]["result"]
    assert result["changed"] is False and result["visuals"][0]["title"] == "Rows by city"
    drawn = client.get(f"/api/notes/{NOTE}/visuals").json()
    assert drawn[0]["rows"] == [["Oslo", 1], ["Rome", 1]]


def test_an_attached_visual_reaches_the_model_as_its_form(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    say(client, use("save_note", note_args(workspace)))
    form = {"on": "o1", "title": "Rows by city", "kind": "bar", "agg": "count", "by": "city"}
    client.put(f"/api/notes/{NOTE}/visuals", json=form)
    item = {"key": "v1", "type": "visual", "id": "v1", "label": "Visual: Rows by city"}
    say(client, use("run_query", {"sql": "select 1"}), [item])
    context = replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '{"type":"visual","id":"v1","title":"Rows by city","form":{"on":"o1"' in context
    assert '"by":"city"' in context
