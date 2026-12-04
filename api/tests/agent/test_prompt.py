# What the model is told and offered: the skill files, the version, the tools, the context.
import json

from api.agent import prompt, tools
from api.agent.context import Context
from api.notes.schema import note_json_schema
from api.tables.schema import Column, Table


def a_table() -> Table:
    columns = [Column(name="carrier", label="Carrier", type="text")]
    return Table(
        id="t_rates", table="rates", name="Rates", file="r.csv", rows=3, columns=columns, hash="h"
    )


def test_the_skill_version_is_read_from_the_frontmatter() -> None:
    assert prompt.skill_version().count(".") == 2


def test_the_system_prompt_is_the_skill_files_in_order() -> None:
    text = prompt.system()
    positions = [text.index(h) for h in ("# Who you are", "# Build a note", "# SQL for a step")]
    assert positions == sorted(positions)
    assert "# Titles, tags and plain lines" in text


def test_every_tool_has_a_description_from_the_skill_folder() -> None:
    assert set(prompt.tool_descriptions()) == {
        "list_tables",
        "describe_table",
        "run_query",
        "save_note",
    }
    assert all(len(d) > 40 for d in prompt.tool_descriptions().values())


def test_four_tools_are_offered_and_only_save_note_is_strict() -> None:
    offered = tools.offered()
    assert [t["name"] for t in offered] == [
        "list_tables",
        "describe_table",
        "run_query",
        "save_note",
    ]
    assert [t["name"] for t in offered if t.get("strict")] == ["save_note"]
    assert offered[-1]["input_schema"] == note_json_schema()
    for tool in offered[:3]:
        assert tool["input_schema"]["additionalProperties"] is False


def test_the_context_has_tables_profiles_the_note_and_the_chat() -> None:
    profile = [{"name": "carrier", "type": "text", "nulls": 0, "distinct": 2}]
    ctx = Context("n1", 1, [a_table()], {"rates": profile}, "ask_1", ["rates"])
    earlier = [{"text": "hi", "reply": "ok", "did": "Changed nothing."}]
    body = json.loads(prompt.context(ctx, None, earlier))
    assert body["tables"][0]["columns"] == profile
    assert body["tables"][0]["more_columns"] == 0
    assert body["note"] is None
    assert body["earlier"] == [{"asked": "hi", "said": "ok", "did": "Changed nothing."}]


def test_a_table_with_no_profile_still_lists_its_columns() -> None:
    ctx = Context("n1", 1, [a_table()], {}, "ask_1", ["rates"])
    body = json.loads(prompt.context(ctx, None, []))
    assert body["tables"][0]["columns"] == [{"name": "carrier", "type": "text"}]
