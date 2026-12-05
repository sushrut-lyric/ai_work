# The browser test's setup: replay mode, the app in this process on a free port, an empty database.
import os
import socket
import threading
import time
from collections.abc import Iterator

import pytest
import uvicorn

PASSPHRASE = "e2e-passphrase"
# Set before any api module is imported, because settings reads the environment once.
os.environ["APP_PASSPHRASE"] = PASSPHRASE
os.environ["LLM_MODE"] = "replay"

from api import db, settings  # noqa: E402
from api.main import app  # noqa: E402
from api.notes import store as notes  # noqa: E402
from api.runs import schemas  # noqa: E402

START_SECONDS = 60


def wipe() -> None:
    """Empties tables, notes and runs, and leaves the one empty note the app expects."""
    with db.connection() as conn:
        runs = [f"r_{r[0]}" for r in conn.execute("select id from app.runs")]
        # every table in raw, not the listed ones: a file still loading when a run stopped has none
        names = [
            r[0]
            for r in conn.execute(
                "select table_name from information_schema.tables where table_schema = 'raw'"
            )
        ]
    schemas.drop(runs)  # first: a kept run holds views on the raw tables
    with db.connection() as conn:
        for name in names:
            conn.execute(f'drop table if exists raw."{name}" cascade')
        conn.execute(
            "truncate app.run_checks, app.run_steps, app.runs, app.versions, app.asks, "
            "app.notes, app.tables cascade"
        )
        notes.ensure(conn, settings.NOTE_ID)


def refuse_to_wipe_data_someone_uses() -> None:
    with db.connection() as conn:
        row = conn.execute("select count(*) from app.tables").fetchone()
    assert row is not None
    if row[0] and not (os.environ.get("CI") or os.environ.get("E2E_WIPE")):
        pytest.exit(
            f"The database holds {row[0]} tables. make e2e empties it. Set E2E_WIPE=1 to go on.",
            returncode=2,
        )


@pytest.fixture(scope="session")
def base_url() -> Iterator[str]:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + START_SECONDS
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.1)
    assert server.started, "The app did not start"
    refuse_to_wipe_data_someone_uses()
    wipe()
    yield f"http://127.0.0.1:{port}"
    wipe()
    server.should_exit = True
    thread.join(timeout=10)
