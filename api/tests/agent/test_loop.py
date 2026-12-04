# The loop with a scripted client: builds, repairs, caps and failures. The model is never called.
from typing import Any

import anthropic
import httpx2
import pytest

from api import db
from api.agent import loop, replay, store, tools
from api.tables.schema import Table

pytestmark = pytest.mark.usefixtures("database")
NOTE = "zz_agent"


def text(words: str) -> dict[str, Any]:
    return {"type": "text", "text": words}


def use(name: str, args: dict[str, Any], tool_id: str = "tu_1") -> dict[str, Any]:
    return {"type": "tool_use", "id": tool_id, "name": name, "input": args}


def turn(*blocks: dict[str, Any]) -> dict[str, Any]:
    done = all(b["type"] == "text" for b in blocks)
    return {"content": list(blocks), "stop_reason": "end_turn" if done else "tool_use"}


def note_args(tables: list[Table], second: str | None = None) -> dict[str, Any]:
    orders, customers = (t.table for t in tables)
    steps = [
        ("s1", "big", f"select * from {orders} where amount >= 20"),
        (
            "s2",
            "with_city",
            second or f"select b.id, c.city from big b join {customers} c using (customer)",
        ),
    ]
    return {
        "title": "Big orders",
        "steps": [
            {
                "id": i,
                "table": t,
                "title": "x",
                "tag": "filter",
                "parts": [{"line": None, "sql": q}],
            }
            for i, t, q in steps
        ],
        "outputs": [{"id": "o1", "step": "s2", "name": "n", "group": "g", "asked_columns": []}],
        "checks": [],
        "assumptions": [{"text": "Big is 20 or more.", "step": "s1"}],
    }


def ask(words: str, *script: dict[str, Any] | Exception) -> dict[str, Any]:
    replay.scripted.load(list(script))
    with db.connection() as conn:
        ask_id = store.create(conn, NOTE, words, [], "replay", "test")
    loop.answer(ask_id)
    with db.connection() as conn:
        last = store.chat(conn, NOTE)[-1]
        last["events"] = store.get(conn, ask_id)["events"]
    return last


def current_version() -> int | None:
    with db.connection() as conn:
        row = conn.execute("select current_version from app.notes where id = %s", (NOTE,))
        found = row.fetchone()
    return None if found is None else found[0]


def test_a_note_builds_on_the_first_try(workspace: list[Table]) -> None:
    done = ask(
        "Big orders with their city",
        turn(use("save_note", note_args(workspace))),
        turn(text("I kept orders of 20 or more and added the city.")),
    )
    assert done["status"] == "done" and done["reply"].startswith("I kept orders")
    assert done["result"]["changed"] is True and done["result"]["version"] == 1
    assert [s["rows"] for s in done["result"]["steps"]] == [3, 2]
    assert done["result"]["assumptions"] == [{"text": "Big is 20 or more.", "step": "s1"}]
    assert current_version() == 1
    kinds = [e["kind"] for e in done["events"]]
    assert kinds == ["model", "tool", "model"]
    first = replay.scripted.calls[0]
    assert first["tools"] == tools.offered()
    assert "zz_runner_orders" in str(first["messages"][0]) and "Big orders with their city" in str(
        first["messages"][0]
    )


def test_a_failed_step_is_repaired_and_the_failed_version_is_kept_out(
    workspace: list[Table],
) -> None:
    broken = note_args(workspace, second="select nope from big")
    done = ask(
        "go",
        turn(use("save_note", broken)),
        turn(use("save_note", note_args(workspace), "tu_2")),
        turn(text("Done.")),
    )
    assert done["result"]["changed"] is True and done["result"]["version"] == 2
    seen = replay.scripted.calls[1]["messages"][-1]["content"][0]["content"]
    assert '"state": "failed"' in seen and "nope" in seen
    with db.connection() as conn:
        found = conn.execute(
            "select n, status from app.versions where note_id = %s order by n", (NOTE,)
        ).fetchall()
    assert found == [(1, "failed"), (2, "current")]


def test_three_repairs_then_the_ask_stops_and_nothing_is_kept(workspace: list[Table]) -> None:
    broken = note_args(workspace, second="select nope from big")
    saves = [turn(use("save_note", broken, f"tu_{i}")) for i in range(4)]
    done = ask("go", *saves)
    assert done["status"] == "failed" and done["result"]["changed"] is False
    assert "3 repairs" in done["result"]["reason"]
    assert current_version() is None
    assert len(replay.scripted.calls) == 4


def test_a_reply_with_no_save_says_nothing_changed(workspace: list[Table]) -> None:
    done = ask("hello", turn(text("I have built it, all done!")))
    assert done["status"] == "done"
    assert done["reply"] == "I have built it, all done!"
    assert done["result"] == {"changed": False, "reason": "No note was saved."}


def test_the_rounds_are_capped(workspace: list[Table]) -> None:
    done = ask("go", *[turn(use("list_tables", {}, f"tu_{i}")) for i in range(9)])
    assert done["status"] == "failed" and "8 rounds" in done["result"]["reason"]
    assert len(replay.scripted.calls) == 8


def test_run_query_reads_the_tables_and_refuses_what_a_step_may_not(workspace: list[Table]) -> None:
    orders = workspace[0].table
    done = ask(
        "look",
        turn(use("run_query", {"sql": f"select customer, amount from {orders} order by id"}, "a")),
        turn(use("run_query", {"sql": "select * from app.notes"}, "b")),
        turn(use("run_query", {"sql": "select nope from " + orders}, "c")),
        turn(text("ok")),
    )
    tool_events = [e for e in done["events"] if e["kind"] == "tool"]
    assert tool_events[0]["result"]["row_count"] == 4
    assert tool_events[0]["result"]["rows"][0] == ["a", 10]
    assert "schema in front" in tool_events[1]["result"]["error"]
    assert "nope" in tool_events[2]["result"]["error"]


def test_describe_table_gives_a_profile_and_sample_rows(workspace: list[Table]) -> None:
    done = ask(
        "look",
        turn(use("describe_table", {"table": workspace[0].table})),
        turn(use("describe_table", {"table": "nothing"}, "b")),
        turn(text("ok")),
    )
    tool_events = [e for e in done["events"] if e["kind"] == "tool"]
    assert len(tool_events[0]["result"]["sample_rows"]) == 4
    assert {c["name"] for c in tool_events[0]["result"]["columns"]} == {"id", "customer", "amount"}
    assert "There is no table nothing" in tool_events[1]["result"]["error"]


def test_asking_again_reuses_the_steps_that_did_not_change(workspace: list[Table]) -> None:
    ask("one", turn(use("save_note", note_args(workspace))), turn(text("first")))
    done = ask("two", turn(use("save_note", note_args(workspace))), turn(text("second")))
    assert done["result"]["version"] == 2
    assert [s["state"] for s in done["result"]["steps"]] == ["reused", "reused"]
    context = replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '"title":"Big orders"' in context and '"asked":"one"' in context


def test_a_model_that_does_not_answer_fails_the_ask_with_a_reason(workspace: list[Table]) -> None:
    request = httpx2.Request("POST", "http://model")
    done = ask("go", anthropic.APITimeoutError(request=request))
    assert done["status"] == "failed"
    assert done["result"]["reason"] == "The model did not answer: APITimeoutError."


def test_a_crash_in_a_tool_ends_the_ask_failed_and_is_raised(
    workspace: list[Table], monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr(tools, "call", broken)
    replay.scripted.load([turn(use("list_tables", {}))])
    with db.connection() as conn:
        ask_id = store.create(conn, NOTE, "go", [], "replay", "test")
    with pytest.raises(RuntimeError):
        loop.answer(ask_id)
    with db.connection() as conn:
        row = store.chat(conn, NOTE)[-1]
    assert row["status"] == "failed" and "boom" in row["result"]["reason"]
