# A workspace for the tests that build notes: two small tables and a cleanup of everything made.
from collections.abc import Iterator

import pytest

from api import db
from api.notes import store as notes
from api.runs import schemas
from api.tables import intake
from api.tables import store as tables_store
from api.tables.schema import Table

NOTE_ID = "zz_runner"
OTHER_NOTE_IDS = ("zz_agent", "zz_route")
ORDERS = b"id,customer,amount\n1,a,10\n2,a,20\n3,b,30\n4,,40\n"
CUSTOMERS = b"customer,city\na,Oslo\nb,Rome\n"


def clean() -> None:
    """Removes everything the tests make, also what an earlier run that stopped half way left."""
    ids_of = "select id from app.runs where note_id = any(%s)"
    mine = [NOTE_ID, *OTHER_NOTE_IDS]
    with db.connection() as conn:
        ids = [r[0] for r in conn.execute(ids_of, (mine,))]
        conn.execute("delete from app.runs where note_id = any(%s)", (mine,))
        conn.execute("delete from app.versions where note_id = any(%s)", (mine,))
        conn.execute("delete from app.asks where note_id = any(%s)", (mine,))
        conn.execute("delete from app.notes where id = any(%s)", (mine,))
    schemas.drop([f"r_{i}" for i in ids])
    with db.connection() as conn:
        for note_id in mine:
            tables_store.drop_note(conn, note_id)


@pytest.fixture
def workspace(database: None) -> Iterator[list[Table]]:
    clean()
    with db.connection() as conn:
        files = [("zz runner orders.csv", ORDERS), ("zz runner customers.csv", CUSTOMERS)]
        for note_id in (*OTHER_NOTE_IDS, NOTE_ID):  # every note has its own copy (G4)
            notes.ensure(conn, note_id)
            results = intake.add_files(conn, note_id, files)
    tables = [r.table for r in results if r.table]  # the copy of NOTE_ID
    assert len(tables) == 2
    yield tables
    clean()
