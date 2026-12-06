# Test setup: a known passphrase, no model calls, and a database only when one is given.
import os
from collections.abc import Iterator

import pytest

# Set before any api module is imported, because settings reads the environment once.
os.environ["APP_PASSPHRASE"] = "test-passphrase"
os.environ["LLM_MODE"] = "replay"

from api import db, health, settings  # noqa: E402
from api.tests.workspace import workspace  # noqa: E402,F401


@pytest.fixture(scope="session")
def migrated() -> Iterator[None]:
    """The Postgres these tests run against: DATABASE_URL, set by `make test` and by CI."""
    if not settings.DATABASE_URL:
        pytest.skip("DATABASE_URL is not set")
    db.open_pool()
    db.migrate()
    yield
    db.close_pool()


@pytest.fixture
def database(migrated: None) -> None:
    # A test that runs the app's lifespan closes the pool when it ends: open it again for the next.
    if not db.is_open():
        db.open_pool()


@pytest.fixture(autouse=True)
def fresh_health_cache() -> None:
    health._deep_cache.update(at=None, result=None)
