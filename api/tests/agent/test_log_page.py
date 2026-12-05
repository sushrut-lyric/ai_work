# The ask log page: written from one row of app.asks, with no database.
from datetime import UTC, datetime, timedelta
from typing import Any

from api.agent import log_page

START = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


def an_ask(**changes: Any) -> dict[str, Any]:
    ask: dict[str, Any] = {
        "id": 7,
        "note_id": "n1",
        "text": "Price <b>carriers</b>",
        "status": "done",
        "reply": "Built it.",
        "result": {"changed": True, "version": 1},
        "events": [
            {
                "kind": "model",
                "ms": 900,
                "stop": "tool_use",
                "usage": {"input_tokens": 1200, "output_tokens": 300},
                "blocks": [
                    {"type": "text", "text": "Saving."},
                    {"type": "tool_use", "name": "save_note", "id": "t", "input": {}},
                ],
            },
            {
                "kind": "tool",
                "name": "run_query",
                "ms": 40,
                "input": {"sql": "select 1"},
                "result": {"error": "relation does not exist"},
            },
        ],
        "model": "claude-sonnet-5-5",
        "skill_version": "0.3.1",
        "tokens_in": 1200,
        "tokens_out": 300,
        "started_at": START,
        "finished_at": START + timedelta(seconds=63.4),
    }
    return ask | changes


def test_the_page_names_the_ask_its_cost_and_each_step_of_it() -> None:
    page = log_page.render(an_ask())
    assert "Ask 7: done" in page and "skill 0.3.1" in page and "63.4 s" in page
    assert "tokens in 1,200, out 300" in page
    assert "1. Model, 900 ms, stop tool_use, 1,200 in, 300 out" in page
    assert "2. Tool run_query, 40 ms" in page and "select 1" in page and "Built it." in page


def test_what_the_builder_typed_cannot_make_markup() -> None:
    page = log_page.render(an_ask())
    assert "&lt;b&gt;carriers&lt;/b&gt;" in page and "<b>carriers</b>" not in page


def test_a_failed_tool_call_is_marked_and_a_running_ask_says_so() -> None:
    page = log_page.render(an_ask(finished_at=None, reply=None, result=None))
    assert "<h2 class='failed'>2. Tool run_query" in page
    assert "still running" in page and "(none)" in page


def test_a_long_result_is_cut_on_the_page() -> None:
    long = {"kind": "tool", "name": "run_query", "ms": 1, "input": {}, "result": "x" * 9_000}
    page = log_page.render(an_ask(events=[long]))
    assert "cut on this page" in page and page.count("x") < 5_000
