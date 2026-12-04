# The skill folder: its structure is a rule, and the agent can only open files that exist.
import re

from api import settings
from api.agent.tools import registry, skill_files

REFERENCES = settings.SKILL_DIR / "references"
HEADINGS = ["1 Understand", "2 Plan", "3 Do", "4 Verify", "5 Report"]


def test_the_folders_are_workflows_mechanics_and_templates() -> None:
    assert {p.name for p in REFERENCES.iterdir()} == {"workflows", "mechanics", "templates"}


def test_a_file_is_named_for_its_folder() -> None:
    for folder, prefix in (("mechanics", "mechanics_"), ("templates", "template_")):
        assert all(p.name.startswith(prefix) for p in (REFERENCES / folder).glob("*.md"))


def test_every_workflow_has_the_five_steps_in_order() -> None:
    for workflow in (REFERENCES / "workflows").glob("*.md"):
        found = re.findall(r"^## (\d [A-Za-z]+)$", workflow.read_text(), re.MULTILINE)
        assert found == HEADINGS, workflow.name


def test_every_file_is_reached_from_the_router_and_every_path_is_real() -> None:
    mentioned = set(
        re.findall(
            r"`((?:workflows|mechanics|templates)/[\w.]+\.md)`", skill_files.text("SKILL.md")
        )
    )
    reached = set(mentioned)
    todo = list(mentioned)
    while todo:
        text = (REFERENCES / todo.pop()).read_text()
        for path in re.findall(
            r"`references/((?:workflows|mechanics|templates)/[\w.]+\.md)`", text
        ):
            assert (REFERENCES / path).is_file(), path
            if path not in reached:
                reached.add(path)
                todo.append(path)
    assert reached == set(skill_files.paths())


def test_the_router_is_short() -> None:
    assert len(skill_files.text("SKILL.md").splitlines()) < 50


def test_read_skill_opens_a_file_and_refuses_the_rest() -> None:
    opened = skill_files.read(None, {"path": "workflows/answer.md"})  # type: ignore[arg-type]
    assert opened["text"].startswith("# Answer a question")
    refused = skill_files.read(None, {"path": "../SKILL.md"})  # type: ignore[arg-type]
    assert "error" in refused and "workflows/answer.md" in refused["error"]


def test_the_tools_file_is_not_a_skill_file_but_gives_every_tool_its_words() -> None:
    assert "mechanics/mechanics_tools.md" not in skill_files.paths()
    assert set(skill_files.tool_descriptions()) == set(registry.HANDLERS)


def test_the_tool_schema_only_allows_paths_that_exist() -> None:
    tool = next(t for t in registry.offered() if t["name"] == "read_skill")
    assert tool["strict"] is True
    assert tool["input_schema"]["properties"]["path"]["enum"] == skill_files.paths()
