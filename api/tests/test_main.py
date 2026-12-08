# Tests for the passphrase gate and the error shape in main.py: no database.
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)  # not used as a context manager, so startup (and the database) is skipped


def test_an_api_path_without_the_cookie_is_refused_in_the_one_error_shape() -> None:
    response = client.get("/api/notes/n1/tables")
    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "passphrase"
    assert body["error"]["message"]


def test_a_wrong_passphrase_is_refused_and_sets_no_cookie() -> None:
    response = client.post("/api/login", json={"passphrase": "wrong"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "passphrase"
    assert "set-cookie" not in response.headers


def test_the_right_passphrase_opens_the_api() -> None:
    session = TestClient(app)
    login = session.post("/api/login", json={"passphrase": "test-passphrase"})
    assert login.status_code == 200
    # No such route exists. A 404 instead of a 401 means the gate let it through.
    assert session.get("/api/nothing-here").status_code == 404
