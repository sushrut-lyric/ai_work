# The note schema: the sample note fits, bad notes do not, and the JSON schema is strict-ready.
import pytest
from pydantic import ValidationError

from api.notes.schema import Note, note_json_schema, step_sql
from api.tests.reference import reference_note


def test_the_sample_note_fits() -> None:
    note = Note.model_validate(reference_note())
    assert [s.id for s in note.steps] == ["s1", "s2", "s3", "s4", "s5"]


def test_an_unknown_field_is_refused() -> None:
    bad = reference_note() | {"extra": 1}
    with pytest.raises(ValidationError):
        Note.model_validate(bad)


def test_a_tag_outside_the_list_is_refused() -> None:
    bad = reference_note()
    bad["steps"][0]["tag"] = "pivot"
    with pytest.raises(ValidationError):
        Note.model_validate(bad)


def test_step_sql_joins_the_parts_and_drops_the_semicolon() -> None:
    note = Note.model_validate(
        {
            "title": "t",
            "steps": [
                {
                    "id": "s1",
                    "table": "a",
                    "title": "x",
                    "tag": "clean",
                    "parts": [{"line": None, "sql": "SELECT 1"}, {"line": "y", "sql": "FROM b;"}],
                }
            ],
            "outputs": [],
            "checks": [],
            "assumptions": [],
        }
    )
    assert step_sql(note.steps[0]) == "SELECT 1\nFROM b"


def test_the_json_schema_has_no_references_and_forbids_extras() -> None:
    schema = note_json_schema()
    text = str(schema)
    assert "$ref" not in text and "$defs" not in text
    assert schema["additionalProperties"] is False
    part = schema["properties"]["steps"]["items"]["properties"]["parts"]["items"]
    assert part["properties"]["line"]["type"] == ["string", "null"]
    assert part["additionalProperties"] is False


def every_object(node: object) -> list[dict[str, object]]:
    found: list[dict[str, object]] = []
    if isinstance(node, dict):
        if node.get("type") == "object":
            found.append(node)
        for value in node.values():
            found += every_object(value)
    elif isinstance(node, list):
        for item in node:
            found += every_object(item)
    return found


def test_every_required_field_is_a_property_and_every_property_is_required() -> None:
    objects = every_object(note_json_schema())
    assert len(objects) == 6  # note, step, part, output, check, assumption
    for obj in objects:
        properties = obj["properties"]
        assert isinstance(properties, dict)
        assert sorted(obj["required"]) == sorted(properties)  # type: ignore[call-overload]


def test_the_fields_called_title_are_kept() -> None:
    schema = note_json_schema()
    assert "title" in schema["properties"]
    assert "title" in schema["properties"]["steps"]["items"]["properties"]
    assert "title" in schema["properties"]["checks"]["items"]["properties"]
