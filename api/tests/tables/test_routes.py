# Tests for a note's tables API end to end: upload, list, preview, delete and Undo, in Postgres.
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from api import db
from api.main import app
from api.notes import store as notes
from api.tables import store

pytestmark = pytest.mark.usefixtures("database")
GOOD = "zz route test good.csv"
OTHER = "zz route test other.csv"
NOTE, SECOND = "zz_tables", "zz_tables_2"
URL = f"/api/notes/{NOTE}/tables"


def _clean() -> None:
    with db.connection() as conn:
        for note_id in (NOTE, SECOND):
            store.drop_note(conn, note_id)
            conn.execute("delete from app.notes where id = %s", (note_id,))


@pytest.fixture
def client() -> Iterator[TestClient]:
    _clean()
    with db.connection() as conn:
        notes.ensure(conn, NOTE)
        notes.ensure(conn, SECOND)
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    yield session
    _clean()


def upload(
    client: TestClient, *files: tuple[str, bytes], url: str = URL
) -> list[dict[str, object]]:
    response = client.post(url, files=[("files", f) for f in files])
    assert response.status_code == 200
    body: list[dict[str, object]] = response.json()
    return body


def test_a_broken_file_among_good_ones_gives_its_reason_and_the_rest_load(
    client: TestClient,
) -> None:
    results = upload(
        client,
        (GOOD, b"Carrier,Cost\nA,1.5\nB,2\n"),
        ("zz route test old.xls", b"\xd0\xcf\x11\xe0"),
        (OTHER, b"x\n1\n"),
    )
    assert [r["ok"] for r in results] == [True, False, True]
    assert "Old Excel format" in str(results[1]["reason"])
    assert results[1]["file"] == "zz route test old.xls"
    table = results[0]["table"]
    assert isinstance(table, dict)
    assert table["id"] == "t_zz_route_test_good" and table["rows"] == 2
    assert table["columns"][1] == {"name": "cost", "label": "Cost", "type": "decimal"}


def test_tables_are_listed_previewed_and_deleted(client: TestClient) -> None:
    upload(client, (GOOD, b"Carrier,Cost\n" + b"".join(b"A,%d\n" % i for i in range(150))))
    listed = client.get(URL).json()
    assert "t_zz_route_test_good" in [t["id"] for t in listed]

    preview = client.get(f"{URL}/t_zz_route_test_good/rows").json()
    assert preview["total"] == 150 and len(preview["rows"]) == 100
    assert preview["columns"] == [
        {"name": "carrier", "type": "text"},
        {"name": "cost", "type": "integer"},
    ]
    assert preview["rows"][0] == ["A", "0"]
    assert len(client.get(f"{URL}/t_zz_route_test_good/rows?limit=5").json()["rows"]) == 5
    assert client.get(f"{URL}/t_zz_route_test_good/rows?limit=500").status_code == 422

    assert client.delete(f"{URL}/t_zz_route_test_good").json() == {"ok": True}
    assert "t_zz_route_test_good" not in [t["id"] for t in client.get(URL).json()]


def test_the_same_file_name_again_replaces_the_table(client: TestClient) -> None:
    upload(client, (GOOD, b"a\n1\n"))
    again = upload(client, (GOOD, b"a\n1\n2\n3\n"))
    table = again[0]["table"]
    assert isinstance(table, dict) and table["rows"] == 3
    ids = [t["id"] for t in client.get(URL).json()]
    assert ids.count("t_zz_route_test_good") == 1


def test_a_table_a_kept_run_reads_is_replaced_and_its_view_reads_the_new_rows(
    client: TestClient,
) -> None:
    upload(client, (GOOD, b"a\n1\n"))
    with db.connection() as conn:  # what a kept run holds: a view onto the raw table
        conn.execute("create schema zz_route_run")
        conn.execute("create view zz_route_run.v as select * from raw_zz_tables.zz_route_test_good")
    try:
        again = upload(client, (GOOD, b"a,b\n1,x\n2,y\n3,z\n"))
        assert again[0]["ok"] is True and again[0]["replaced"] is True
        with db.connection() as conn:
            found = conn.execute("select count(*), max(b) from zz_route_run.v").fetchone()
        assert found == (3, "z")
    finally:
        with db.connection() as conn:
            conn.execute("drop schema zz_route_run cascade")


def test_an_unknown_table_is_not_found_in_the_error_shape(client: TestClient) -> None:
    for response in (
        client.get(f"{URL}/t_nope/rows"),
        client.delete(f"{URL}/t_nope"),
    ):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


def test_the_table_limit_refuses_the_extra_file_and_says_why(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from api import settings

    upload(client, (GOOD, b"a\n1\n"))
    with db.connection() as conn:
        used = conn.execute(
            "select count(*) from app.tables where note_id = %s", (NOTE,)
        ).fetchone()
    assert used is not None
    monkeypatch.setattr(settings, "MAX_TABLES", used[0])
    refused = upload(client, (OTHER, b"a\n1\n"))
    assert refused[0]["ok"] is False and "limit" in str(refused[0]["reason"])


def test_an_upload_is_refused_with_its_reason_when_the_database_is_nearly_full(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = [t["id"] for t in client.get(URL).json()]
    monkeypatch.setattr(store, "database_fill", lambda _conn: 0.7)
    results = upload(client, (GOOD, b"Carrier,Cost\nA,1\n"))
    assert results[0]["ok"] is False
    assert "70% full" in str(results[0]["reason"]) and "try again" in str(results[0]["reason"])
    assert [t["id"] for t in client.get(URL).json()] == before


def test_two_notes_each_have_a_table_of_one_name_and_list_only_their_own(
    client: TestClient,
) -> None:
    upload(client, (GOOD, b"a\n1\n"))
    upload(client, (GOOD, b"a\n1\n2\n"), url=f"/api/notes/{SECOND}/tables")
    mine = client.get(URL).json()
    theirs = client.get(f"/api/notes/{SECOND}/tables").json()
    assert [t["rows"] for t in mine] == [1] and [t["rows"] for t in theirs] == [2]
    assert "home" not in mine[0]  # where the rows live is never sent to the page
    assert client.delete(f"{URL}/t_zz_route_test_good").json() == {"ok": True}
    assert [t["rows"] for t in client.get(f"/api/notes/{SECOND}/tables").json()] == [2]


def test_a_deleted_table_comes_back_with_undo_until_the_note_s_tables_change_again(
    client: TestClient,
) -> None:
    upload(client, (GOOD, b"a\n1\n"))
    assert client.delete(f"{URL}/t_zz_route_test_good").json() == {"ok": True}
    assert client.get(URL).json() == []
    assert client.post(f"{URL}/t_zz_route_test_good/restore").json() == {"ok": True}
    assert client.get(f"{URL}/t_zz_route_test_good/rows").json()["total"] == 1
    assert client.delete(f"{URL}/t_zz_route_test_good").json() == {"ok": True}
    upload(client, (OTHER, b"x\n1\n"))  # the note's tables change: the deleted one is dropped
    assert client.post(f"{URL}/t_zz_route_test_good/restore").status_code == 404
    with db.connection() as conn:
        found = conn.execute("select to_regclass('raw_zz_tables.zz_route_test_good')").fetchone()
    assert found == (None,)
