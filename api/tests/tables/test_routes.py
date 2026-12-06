# Tests for the tables API end to end: upload, list, preview, delete, in Postgres.
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from api import db
from api.main import app
from api.tables import store

pytestmark = pytest.mark.usefixtures("database")
GOOD = "zz route test good.csv"
OTHER = "zz route test other.csv"


@pytest.fixture
def client() -> Iterator[TestClient]:
    session = TestClient(app)
    assert session.post("/api/login", json={"passphrase": "test-passphrase"}).status_code == 200
    yield session
    with db.connection() as conn:
        for name in ("zz_route_test_good", "zz_route_test_other"):
            conn.execute("delete from app.tables where name = %s", (name,))
            conn.execute(f'drop table if exists raw."{name}"')


def upload(client: TestClient, *files: tuple[str, bytes]) -> list[dict[str, object]]:
    response = client.post("/api/tables", files=[("files", f) for f in files])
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
    listed = client.get("/api/tables").json()
    assert "t_zz_route_test_good" in [t["id"] for t in listed]

    preview = client.get("/api/tables/t_zz_route_test_good/rows").json()
    assert preview["total"] == 150 and len(preview["rows"]) == 100
    assert preview["columns"] == [
        {"name": "carrier", "type": "text"},
        {"name": "cost", "type": "integer"},
    ]
    assert preview["rows"][0] == ["A", "0"]
    assert len(client.get("/api/tables/t_zz_route_test_good/rows?limit=5").json()["rows"]) == 5
    assert client.get("/api/tables/t_zz_route_test_good/rows?limit=500").status_code == 422

    assert client.delete("/api/tables/t_zz_route_test_good").json() == {"ok": True}
    assert "t_zz_route_test_good" not in [t["id"] for t in client.get("/api/tables").json()]


def test_the_same_file_name_again_replaces_the_table(client: TestClient) -> None:
    upload(client, (GOOD, b"a\n1\n"))
    again = upload(client, (GOOD, b"a\n1\n2\n3\n"))
    table = again[0]["table"]
    assert isinstance(table, dict) and table["rows"] == 3
    ids = [t["id"] for t in client.get("/api/tables").json()]
    assert ids.count("t_zz_route_test_good") == 1


def test_a_table_a_kept_run_reads_is_replaced_and_its_view_reads_the_new_rows(
    client: TestClient,
) -> None:
    upload(client, (GOOD, b"a\n1\n"))
    with db.connection() as conn:  # what a kept run holds: a view onto the raw table
        conn.execute("create schema zz_route_run")
        conn.execute('create view zz_route_run.v as select * from raw."zz_route_test_good"')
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
        client.get("/api/tables/t_nope/rows"),
        client.delete("/api/tables/t_nope"),
    ):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


def test_the_table_limit_refuses_the_extra_file_and_says_why(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from api import settings

    upload(client, (GOOD, b"a\n1\n"))
    with db.connection() as conn:
        used = conn.execute("select count(*) from app.tables").fetchone()
    assert used is not None
    monkeypatch.setattr(settings, "MAX_TABLES", used[0])
    refused = upload(client, (OTHER, b"a\n1\n"))
    assert refused[0]["ok"] is False and "limit" in str(refused[0]["reason"])


def test_an_upload_is_refused_with_its_reason_when_the_database_is_nearly_full(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = [t["id"] for t in client.get("/api/tables").json()]
    monkeypatch.setattr(store, "database_fill", lambda _conn: 0.7)
    results = upload(client, (GOOD, b"Carrier,Cost\nA,1\n"))
    assert results[0]["ok"] is False
    assert "70% full" in str(results[0]["reason"]) and "try again" in str(results[0]["reason"])
    assert [t["id"] for t in client.get("/api/tables").json()] == before
