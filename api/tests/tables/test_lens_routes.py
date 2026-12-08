# Over HTTP: the rows of an input and of an output through a lens, and the CSV of what passes.
import pytest
from fastapi.testclient import TestClient

from api import settings
from api.tables.schema import Table
from api.tests.agent.test_routes import NOTE
from api.tests.compare.test_rerun import built, client  # noqa: F401

pytestmark = pytest.mark.usefixtures("database")
BIG = '[{"column":"amount","op":"gt","value":"15"}]'


def test_a_filter_counts_every_row_that_passes_and_the_sort_orders_them(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
) -> None:
    orders = workspace[0].id
    found = client.get(
        f"/api/notes/{NOTE}/tables/{orders}/rows?sort=amount:desc&filter={BIG}"
    ).json()
    assert found["total"] == 3 and [r[0] for r in found["rows"]] == ["4", "3", "2"]
    assert len(found["columns"]) == 3  # every column: the page hides its own
    assert client.get(f"/api/notes/{NOTE}/tables/{orders}/rows?filter=nope").status_code == 400
    built(client, workspace)
    rome = '[{"column":"city","op":"has","value":"rom"}]'
    out = client.get(f"/api/notes/{NOTE}/rows/o1?filter={rome}").json()
    assert out["total"] == 1 and out["rows"] == [["3", "Rome"]]


def test_the_csv_has_the_rows_that_pass_in_order_and_says_when_it_stops(
    client: TestClient,  # noqa: F811
    workspace: list[Table],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built(client, workspace)
    sent = client.get(f"/api/notes/{NOTE}/rows/o1.csv?cols=city&sort=city:desc")
    assert sent.status_code == 200 and sent.headers["x-rows-cut"] == "false"
    assert sent.text.splitlines() == ["city", "Rome", "Oslo"]
    filtered = client.get(
        f"/api/notes/{NOTE}/tables/{workspace[0].id}/rows.csv?filter={BIG}&sort=id"
    )
    assert filtered.text.splitlines() == ["id,customer,amount", "2,a,20", "3,b,30", "4,,40"]
    monkeypatch.setattr(settings, "DOWNLOAD_MAX", 1)
    cut = client.get(f"/api/notes/{NOTE}/tables/{workspace[0].id}/rows.csv")
    assert cut.headers["x-rows-cut"] == "true" and len(cut.text.splitlines()) == 2
