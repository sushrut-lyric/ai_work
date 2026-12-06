# The list of versions and what a version reads that is gone, with no database.
from datetime import UTC, datetime

from api.changes.versions import listed, missing
from api.notes.schema import Note


def doc(*steps: tuple[str, str, str], checks: int = 0) -> dict[str, object]:
    return {
        "title": "t",
        "steps": [
            {"id": i, "table": t, "title": i, "tag": "filter", "parts": [{"sql": q, "line": ""}]}
            for i, t, q in steps
        ],
        "outputs": [
            {"id": "o1", "step": steps[-1][0], "name": "Out", "group": "g1", "asked_columns": []}
        ],
        "checks": [
            {"id": f"c{k}", "on": "o1", "title": f"check {k}", "sql": "select 1 where false"}
            for k in range(checks)
        ],
        "assumptions": [],
    }


ONE = ("s1", "big", "select * from orders where amount >= 20")
TWO = ("s2", "with_city", "select b.id, c.city from big b join customers c using (customer)")
OSLO = ("s2", "with_city", TWO[2] + " where c.city = 'Oslo'")
AT = datetime(2026, 12, 7, 9, 30, tzinfo=UTC)


def row(n: int, status: str, ask: str | None, d: dict[str, object]) -> dict[str, object]:
    return {"n": n, "status": status, "doc": d, "at": AT, "ask": ask}


def test_the_list_is_newest_first_with_what_each_version_changed() -> None:
    found = listed(
        [
            row(1, "old", "Big orders", doc(ONE, TWO)),
            row(2, "old", "Only Oslo", doc(ONE, OSLO)),
            row(4, "current", None, doc(ONE, OSLO, checks=1)),
        ]
    )
    assert [v["n"] for v in found] == [4, 2, 1]
    assert [v["current"] for v in found] == [True, False, False]
    assert found[2]["changed"] is None  # the first version changed nothing before it
    assert found[1]["changed"] == {"added": 0, "modified": 1, "removed": 0}
    assert found[0]["changed"] == {"added": 1, "modified": 0, "removed": 0}
    assert found[0]["ask"] is None and found[1]["ask"] == "Only Oslo"
    assert found[0]["at"] == AT.isoformat()


def test_a_version_that_reads_a_deleted_table_names_it() -> None:
    note = Note.model_validate(doc(ONE, TWO))
    assert missing(note, {"orders", "customers"}, {"orders", "customers"}) == []
    assert missing(note, {"orders"}, {"orders", "customers"}) == ["customers"]
    # a step's own table is never missing, and a table it was not built on is unknown
    assert missing(note, {"orders", "customers"}, set()) == []
