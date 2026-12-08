# The loop with a scripted client: builds, repairs, caps and failures. The model is never called.
from typing import Any

import anthropic
import httpx2
import pytest

from api import db, settings
from api.agent import store
from api.agent.ask import loop, replay
from api.agent.tools import registry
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


def note_args(
    tables: list[Table], second: str | None = None, checks: list[dict[str, str]] | None = None
) -> dict[str, Any]:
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
        "checks": checks or [],
        "assumptions": [{"text": "Big is 20 or more.", "step": "s1"}],
    }


def change_args(
    tables: list[Table], second: str | None = None, checks: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    """change_note: put step s2 with this SQL, and these checks. Every other list is empty."""
    built = note_args(tables, second)
    puts = [{"step": built["steps"][1], "after": "s1"}] if second else []
    return {
        "say": "Changed it.",
        "put_steps": puts,
        "delete_steps": [],
        "put_outputs": [],
        "delete_outputs": [],
        "put_checks": checks or [],
        "delete_checks": [],
        "put_assumptions": [],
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
    assert first["tools"] == registry.offered()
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
    assert done["result"] == {"changed": False, "reason": "The note is as it was."}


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


def test_a_change_runs_only_what_changed_and_waits_as_a_draft(workspace: list[Table]) -> None:
    ask("one", turn(use("save_note", note_args(workspace))), turn(text("first")))
    oslo = (
        f"select b.id, c.city from big b join {workspace[1].table} c "
        "using (customer) where c.city = 'Oslo'"
    )
    done = ask("two", turn(use("change_note", change_args(workspace, oslo))), turn(text("second")))
    block = done["result"]
    assert block["draft"] is True and block["version"] == 2 and done["draft"] == "draft"
    assert [s["state"] for s in block["steps"]] == ["reused", "ran"]
    assert current_version() == 1
    change = [e for e in done["events"] if e["kind"] == "tool"][0]["result"]
    assert change["marks"] == {"added": [], "modified": ["s2"], "deleted": [], "affected": []}
    context = replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '"title":"Big orders"' in context and '"asked":"one"' in context


def test_with_a_note_built_save_note_is_not_offered(workspace: list[Table]) -> None:
    ask("one", turn(use("save_note", note_args(workspace))), turn(text("first")))
    done = ask("two", turn(use("save_note", note_args(workspace))), turn(text("no")))
    refused = [e for e in done["events"] if e["kind"] == "tool"][0]["result"]
    assert "no tool save_note" in refused["error"] and current_version() == 1
    names = [t["name"] for t in replay.scripted.calls[0]["tools"]]
    assert "change_note" in names and "save_note" not in names


def test_three_failed_repairs_keep_no_draft(workspace: list[Table]) -> None:
    ask("one", turn(use("save_note", note_args(workspace))), turn(text("first")))
    broken = change_args(workspace, "select nope from big")
    tries = [turn(use("change_note", broken, f"tu_{i}")) for i in range(4)]
    done = ask("two", *tries)
    assert done["status"] == "failed" and done["result"]["changed"] is False
    with db.connection() as conn:
        found = conn.execute(
            "select count(*) from app.versions where note_id = %s and status = 'draft'", (NOTE,)
        ).fetchone()
    assert found is not None and found[0] == 0 and current_version() == 1


def test_a_model_that_does_not_answer_fails_the_ask_with_a_reason(workspace: list[Table]) -> None:
    request = httpx2.Request("POST", "http://model")
    done = ask("go", anthropic.APITimeoutError(request=request))
    assert done["status"] == "failed"
    assert done["result"]["reason"] == "The model did not answer: APITimeoutError. Try again."


def test_a_crash_in_a_tool_ends_the_ask_failed_and_is_raised(
    workspace: list[Table], monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr(registry, "call", broken)
    replay.scripted.load([turn(use("list_tables", {}))])
    with db.connection() as conn:
        ask_id = store.create(conn, NOTE, "go", [], "replay", "test")
    with pytest.raises(RuntimeError):
        loop.answer(ask_id)
    with db.connection() as conn:
        row = store.chat(conn, NOTE)[-1]
    assert row["status"] == "failed" and "boom" in row["result"]["reason"]


def test_after_a_save_the_new_steps_can_be_read_in_the_same_ask(workspace: list[Table]) -> None:
    done = ask(
        "build, then look",
        turn(use("save_note", note_args(workspace))),
        turn(use("run_query", {"sql": "select count(*) as n from big"}, "b")),
        turn(text("ok")),
    )
    looked = [e for e in done["events"] if e["kind"] == "tool"][1]["result"]
    assert looked["rows"] == [[3]]


def test_a_question_leaves_the_note_and_its_version_alone(workspace: list[Table]) -> None:
    ask("build", turn(use("save_note", note_args(workspace))), turn(text("built")))
    done = ask(
        "How many rows are in big?",
        turn(use("run_query", {"sql": "select count(*) as n from big"})),
        turn(text("Three rows.")),
    )
    assert done["reply"] == "Three rows."
    assert done["result"] == {"changed": False, "reason": "The note is as it was."}
    assert current_version() == 1
    context = replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '"state":"built"' in context and '"rows_of_each_step":{"s1":3,"s2":2}' in context
    first = replay.scripted.calls[1]["messages"][0]["content"][0]["text"]
    assert '"state":"built"' in first


def test_the_first_ask_is_told_there_is_no_note(workspace: list[Table]) -> None:
    ask("go", turn(text("What do you need?")))
    context = replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '"state":"none"' in context and '"rows_of_each_step":{}' in context


def test_the_system_prompt_is_the_router_alone(workspace: list[Table]) -> None:
    ask("go", turn(text("ok")))
    system = replay.scripted.calls[0]["system"]
    assert system.startswith("---\nname: nct-ai-first") and "Which file to open" in system
    assert "# Build a note" not in system


def test_opening_skill_files_does_not_use_up_the_rounds(workspace: list[Table]) -> None:
    opens = [turn(use("read_skill", {"path": "workflows/build.md"}, f"r{i}")) for i in range(3)]
    work = [turn(use("list_tables", {}, f"w{i}")) for i in range(7)]
    done = ask("go", *opens, *work, turn(text("done")))
    assert done["status"] == "done"
    opened = [e for e in done["events"] if e["kind"] == "tool" and e["name"] == "read_skill"]
    assert len(opened) == 3 and opened[0]["result"]["text"].startswith("# Build a note")


def test_a_model_that_only_opens_files_is_stopped(workspace: list[Table]) -> None:
    opens = [turn(use("read_skill", {"path": "workflows/build.md"}, f"r{i}")) for i in range(8)]
    done = ask("go", *opens)
    assert done["status"] == "failed" and "opening files" in done["result"]["reason"]


def a_check(cid: str, on: str, query: str) -> dict[str, str]:
    return {"id": cid, "on": on, "title": f"Rule {cid}", "sql": query}


def test_a_check_only_ask_keeps_every_step_and_waits_as_a_draft(workspace: list[Table]) -> None:
    ask("one", turn(use("save_note", note_args(workspace))), turn(text("first")))
    rule = a_check("c1", "s1", "select * from big where customer is null")
    done = ask(
        "Add a check: no blank customer",
        turn(use("change_note", change_args(workspace, checks=[rule]))),
        turn(text("Added.")),
    )
    block = done["result"]
    assert block["version"] == 2 and block["reran"] == 0 and block["draft"] is True
    assert current_version() == 1  # G9: only Accept makes it a version
    assert [s["state"] for s in block["steps"]] == ["reused", "reused"]
    assert block["diff"]["added"] == [{"id": "c1", "title": "Rule c1"}]
    assert block["checks"] == {
        "n": 1,
        "failed": [{"id": "c1", "title": "Rule c1", "rows": 1}],
        "errored": [],
    }


def test_the_model_is_told_how_each_check_ended(workspace: list[Table]) -> None:
    rule = a_check("c1", "s1", "select * from big where customer is null")
    ask("one", turn(use("save_note", note_args(workspace, checks=[rule]))), turn(text("first")))
    ask("two", turn(text("Nothing to do.")))
    context = replay.scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '"checks_of_each":{"c1":{"state":"failed","rows":1,"error":null}}' in context


def test_an_ask_past_its_seconds_fails_and_the_last_good_version_stays(
    workspace: list[Table], monkeypatch: pytest.MonkeyPatch
) -> None:
    ask("one", turn(use("save_note", note_args(workspace))), turn(text("first")))
    monkeypatch.setattr(settings, "ASK_SECONDS", 0)
    done = ask("two", turn(text("never asked")))
    assert done["status"] == "failed" and done["result"]["changed"] is False
    assert done["result"]["reason"].endswith("Try again.")
    assert current_version() == 1
    assert len(replay.scripted.calls) == 0


def test_an_ask_past_its_tokens_stops_before_the_next_round(workspace: list[Table]) -> None:
    heavy = turn(use("list_tables", {}))
    heavy["usage"] = {"input_tokens": settings.ASK_TOKEN_CEILING + 1}
    done = ask("go", heavy, turn(text("never asked")))
    assert done["status"] == "failed" and "tokens" in done["result"]["reason"]
    assert len(replay.scripted.calls) == 1 and current_version() is None


def test_a_note_cut_off_by_the_model_limit_is_not_kept(workspace: list[Table]) -> None:
    cut = {"content": [text("The note starts")], "stop_reason": "max_tokens"}
    ask("one", turn(use("save_note", note_args(workspace))), turn(text("first")))
    done = ask("two", cut)
    assert done["status"] == "failed" and "ran out of room" in done["result"]["reason"]
    assert done["result"]["reason"].endswith("Try again.") and current_version() == 1


def test_a_step_with_no_rows_is_built_and_says_zero(workspace: list[Table]) -> None:
    none = "select b.id, c.city from big b join zz_runner_customers c using (customer) where false"
    done = ask(
        "go", turn(use("save_note", note_args(workspace, second=none))), turn(text("Built."))
    )
    assert done["status"] == "done" and done["result"]["changed"] is True
    assert [s["rows"] for s in done["result"]["steps"]] == [3, 0]
