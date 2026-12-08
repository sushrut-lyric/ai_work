# What the model is told and offered: the skill files, the version, the tools, the context.
import json

from api import settings
from api.agent.ask import prompt
from api.agent.tools import registry, skill_files
from api.agent.tools.context import Context
from api.notes.schema import note_json_schema
from api.tables.schema import Column, Table


def a_table() -> Table:
    columns = [Column(name="carrier", label="Carrier", type="text")]
    return Table(
        id="t_rates",
        table="rates",
        name="Rates",
        file="r.csv",
        rows=3,
        columns=columns,
        hash="h",
        home="raw_n1",
    )


def test_the_skill_version_is_read_from_the_frontmatter() -> None:
    assert skill_files.version().count(".") == 2


def test_the_system_prompt_is_the_router_alone() -> None:
    text = prompt.system()
    assert "# Who you are" in text
    assert "workflows/build.md" in text
    assert "# SQL for a step" not in text


def test_every_tool_has_a_description_from_the_skill_folder() -> None:
    assert set(skill_files.tool_descriptions()) == {
        "read_skill",
        "list_tables",
        "describe_table",
        "run_query",
        "save_note",
        "change_note",
        "compare_with_query",
        "save_visuals",
    }
    assert all(len(d) > 40 for d in skill_files.tool_descriptions().values())


def test_six_tools_are_offered_and_only_two_are_strict() -> None:
    offered = registry.offered()
    assert [t["name"] for t in offered] == [
        "read_skill",
        "list_tables",
        "describe_table",
        "run_query",
        "save_note",
        "compare_with_query",
    ]
    assert [t["name"] for t in offered if t.get("strict")] == ["read_skill", "save_note"]
    assert offered[4]["input_schema"] == note_json_schema()
    for tool in offered[2:4]:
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


def test_the_context_says_how_each_check_ended() -> None:
    ctx = Context("n1", 1, [a_table()], {}, "ask_1", ["rates"])
    ended = {"c1": {"state": "failed", "rows": 3, "error": None}}
    body = json.loads(prompt.context(ctx, None, [], None, ended))
    assert body["checks_of_each"] == ended
    assert json.loads(prompt.context(ctx, None, []))["checks_of_each"] == {}


def test_a_table_of_sixty_columns_is_profiled_for_forty_and_names_the_rest() -> None:
    columns = [Column(name=f"c{i}", label=f"C{i}", type="text") for i in range(60)]
    wide = Table(
        id="t_w",
        table="wide",
        name="Wide",
        file="w.csv",
        rows=1,
        columns=columns,
        hash="h",
        home="raw_n1",
    )
    ctx = Context("n1", 1, [wide], {}, "ask_1", ["wide"])
    body = json.loads(prompt.context(ctx, None, []))
    shown = body["tables"][0]
    assert len(shown["columns"]) == settings.PROFILE_COLUMNS == 40
    assert shown["more_columns"] == 20


def test_what_was_attached_is_given_as_id_and_sql() -> None:
    from api.notes.schema import Note
    from api.tests.reference import reference_note

    note = Note.model_validate(reference_note())
    items = [
        {"key": "s2", "type": "step", "id": "s2", "label": "Step"},
        {"key": "s2:1", "type": "line", "id": "s2", "label": "Line 1"},
        {"key": "c3", "type": "check", "id": "c3", "label": "Check"},
    ]
    body = json.loads(prompt.with_attached("{}", items, note))
    step, line, check = body["attached"]
    assert step["id"] == "s2" and "atd_quarter" in step["sql"]
    assert line["line"] == next(p.line for p in note.steps[1].parts if p.line)
    assert check["sql"] == note.checks[2].sql


def test_an_attached_group_is_given_as_its_steps_outputs_and_tables() -> None:
    from api.notes.schema import Note
    from api.tests.reference import reference_note

    note = Note.model_validate(reference_note())
    groups = [
        {"id": "g1", "name": "Prices", "steps": ["s1", "s2"], "inputs": ["t_a"], "outputs": ["o1"]}
    ]
    item = {"key": "g1", "type": "group", "id": "g1", "label": "Group: Prices"}
    (group,) = json.loads(prompt.with_attached("{}", [item], note, groups))["attached"]
    assert group["name"] == "Prices" and group["tables"] == ["t_a"]
    assert [s["id"] for s in group["steps"]] == ["s1", "s2"]
    assert group["steps"][0]["title"] == note.steps[0].title
    assert group["outputs"] == [{"id": "o1", "name": note.outputs[0].name}]
