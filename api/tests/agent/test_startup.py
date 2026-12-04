# After a restart: what was running is over, and the last good version is still current.
import pytest

from api import db, settings
from api.agent import store
from api.main import _recover
from api.notes import store as notes
from api.notes.schema import Note
from api.runs import schemas
from api.runs import store as runs
from api.tables.schema import Table
from api.tests.agent.ask.test_loop import note_args

pytestmark = pytest.mark.usefixtures("database")
NOTE = "zz_agent"


def test_a_restart_mid_build_fails_what_was_running_and_keeps_the_last_good_version(
    workspace: list[Table], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "NOTE_ID", NOTE)
    note = Note.model_validate(note_args(workspace))
    with db.connection() as conn:
        good = notes.create_version(conn, NOTE, note, None)
        notes.make_current(conn, NOTE, good)
        ask_id = store.create(conn, NOTE, "again", [], "replay", "test")
        building = notes.create_version(conn, NOTE, note, ask_id)
        run_id = runs.create_run(conn, NOTE, building, {}, [("s1", "big", [])], [])
        schemas.make(conn, f"r_{run_id}", workspace)
        schemas.make(conn, f"ask_{ask_id}", workspace)

    _recover()

    with db.connection() as conn:
        asked = store.chat(conn, NOTE)[-1]
        statuses = conn.execute(
            "select n, status from app.versions where note_id = %s order by n", (NOTE,)
        ).fetchall()
        run = conn.execute("select status from app.runs where id = %s", (run_id,)).fetchone()
        left = conn.execute(
            "select count(*) from pg_namespace where nspname in (%s, %s)",
            (f"r_{run_id}", f"ask_{ask_id}"),
        ).fetchone()
    assert asked["status"] == "failed" and "restarted" in asked["result"]["reason"]
    assert statuses == [(good, "current"), (building, "failed")]
    assert run == ("interrupted",)
    assert left == (0,)
