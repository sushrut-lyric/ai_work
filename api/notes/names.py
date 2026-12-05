# Renaming in place: the note's title, a group, or the title of a step, output or check. Pure.
from api.errors import AppError
from api.notes.schema import Note

NOTE = "note"  # the id the page sends for the note's own title
NOT_NAMED = "That card has no name to change here."
TABLE_NAME = "A table keeps the name of its file. Upload it again under another name."


def rename(note: Note, element: str, name: str) -> tuple[Note, str]:
    """The note with one name changed, and the name it replaced. Names are not SQL: nothing runs."""
    name = name.strip()
    if not name:
        raise AppError("bad_name", "A name cannot be empty.")
    if element == NOTE:
        return note.model_copy(update={"title": name}), note.title
    if element.startswith("t_"):
        raise AppError("bad_name", TABLE_NAME)
    if element.startswith("g") and element[1:].isdigit():
        return _group(note, int(element[1:]), name)
    for field, key in (("steps", "title"), ("outputs", "name"), ("checks", "title")):
        cards = getattr(note, field)
        at = next((i for i, c in enumerate(cards) if c.id == element), None)
        if at is not None:
            was = getattr(cards[at], key)
            changed = [*cards[:at], cards[at].model_copy(update={key: name}), *cards[at + 1 :]]
            return note.model_copy(update={field: changed}), was
    raise AppError("not_found", NOT_NAMED)


def _group(note: Note, n: int, name: str) -> tuple[Note, str]:
    """Group gN is drawn for output N (api/notes/view.py), and takes its name from that output."""
    if not 1 <= n <= len(note.outputs):
        raise AppError("not_found", NOT_NAMED)
    output = note.outputs[n - 1]
    outputs = list(note.outputs)
    outputs[n - 1] = output.model_copy(update={"group": name})
    return note.model_copy(update={"outputs": outputs}), output.group
