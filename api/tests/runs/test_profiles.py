# Over HTTP: each column of an input, and of a step's table, worked out on first open and kept.
import pytest
from fastapi.testclient import TestClient

from api import db
from api.tables.schema import Table
from api.tests.agent.test_routes import NOTE
from api.tests.compare.test_rerun import built, client  # noqa: F401

pytestmark = pytest.mark.usefixtures("database")


def test_an_input_gives_the_profile_made_at_upload(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    found = client.get(f"/api/notes/{NOTE}/profile/{workspace[0].id}").json()
    customer = next(c for c in found if c["name"] == "customer")
    assert (customer["rows"], customer["nulls"], customer["distinct"]) == (4, 1, 2)
    assert customer["top"] == [["a", 2], ["b", 1]]


def test_an_output_is_profiled_once_and_kept(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    first = client.get(f"/api/notes/{NOTE}/profile/o1").json()
    assert [c["name"] for c in first] == ["id", "city"]
    assert first[1]["top"] == [["Oslo", 1], ["Rome", 1]] and first[1]["rows"] == 2
    with db.connection() as conn:
        kept = conn.execute(
            "select s.profile from app.run_steps s join app.runs r on r.id = s.run_id "
            "where r.note_id = %s and s.step_id = 's2'",
            (NOTE,),
        ).fetchone()
    assert kept is not None and kept[0] == first
    assert client.get(f"/api/notes/{NOTE}/profile/o1").json() == first


def test_a_card_that_is_not_there_is_refused(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    built(client, workspace)
    assert client.get(f"/api/notes/{NOTE}/profile/s9").status_code == 404
    assert client.get(f"/api/notes/{NOTE}/profile/t_zz_nothing").status_code == 404
