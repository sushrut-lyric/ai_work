# Renaming in place, with no database: every kind of name, and what is refused.
import pytest

from api.errors import AppError
from api.notes.names import rename
from api.notes.schema import Note
from api.tests.reference import reference_note


def sample() -> Note:
    return Note.model_validate(reference_note())


def test_the_note_title_is_renamed_and_the_old_one_given_back() -> None:
    got, was = rename(sample(), "note", "  Port costs  ")
    assert got.title == "Port costs" and was == sample().title
    assert got.steps == sample().steps  # nothing else moves


def test_a_step_output_and_check_are_renamed_by_id() -> None:
    note = sample()
    step, out, check = note.steps[1], note.outputs[0], note.checks[0]
    got, was = rename(note, step.id, "Keep Q2 rates")
    assert got.steps[1].title == "Keep Q2 rates" and was == step.title
    assert got.steps[1].parts == step.parts  # the SQL is untouched
    got, was = rename(note, out.id, "Costs")
    assert got.outputs[0].name == "Costs" and was == out.name
    got, was = rename(note, check.id, "One row each")
    assert got.checks[0].title == "One row each" and was == check.title


def test_a_group_takes_its_name_from_its_output() -> None:
    note = sample()
    got, was = rename(note, "g1", "Ocean")
    assert got.outputs[0].group == "Ocean" and was == note.outputs[0].group


@pytest.mark.parametrize("element", ["t_ocean_rates", "g0", "g9", "s99"])
def test_tables_loose_steps_and_unknown_ids_are_refused(element: str) -> None:
    with pytest.raises(AppError):
        rename(sample(), element, "x")


def test_an_empty_name_is_refused() -> None:
    with pytest.raises(AppError):
        rename(sample(), "note", "   ")
