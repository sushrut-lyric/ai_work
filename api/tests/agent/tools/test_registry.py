# Which tools the state of the note offers (POC-PLAN.md 5.7), with no database.
from api.agent.tools import registry
from api.agent.tools.context import Context


def names(state: str) -> list[str]:
    return [t["name"] for t in registry.offered(state)]


def test_with_no_note_the_agent_can_build_but_not_change() -> None:
    assert "save_note" in names("none") and "change_note" not in names("none")


def test_a_built_note_or_a_draft_is_changed_never_rebuilt() -> None:
    for state in ("built", "draft"):
        assert "change_note" in names(state) and "save_note" not in names(state)
        assert {"run_query", "describe_table", "read_skill"} <= set(names(state))


def test_change_note_is_strict_and_asks_for_the_eight_lists() -> None:
    tool = next(t for t in registry.offered("built") if t["name"] == "change_note")
    assert tool["strict"] is True
    assert tool["input_schema"]["required"] == [
        "say",
        "put_steps",
        "delete_steps",
        "put_outputs",
        "delete_outputs",
        "put_checks",
        "delete_checks",
        "put_assumptions",
    ]
    assert "$defs" not in str(tool["input_schema"])


def test_a_tool_the_state_does_not_offer_is_refused() -> None:
    ctx = Context("n", 1, [], {}, "ask_1", [], state="built")
    assert "error" in registry.call(ctx, "save_note", {})
