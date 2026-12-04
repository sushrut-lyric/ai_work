# Which cards a new version added, changed or removed, found by id. Pure.
from typing import Any

from api.notes.schema import Note

Cards = dict[str, list[dict[str, str]]]


def _steps(note: Note) -> dict[str, tuple[str, tuple[Any, ...]]]:
    return {
        s.id: (s.title, (s.table, s.title, s.tag, "\n".join(p.sql for p in s.parts)))
        for s in note.steps
    }


def _outputs(note: Note) -> dict[str, tuple[str, tuple[Any, ...]]]:
    return {o.id: (o.name, (o.step, o.name, o.group, tuple(o.asked_columns))) for o in note.outputs}


def cards_changed(old: Note | None, new: Note) -> Cards | None:
    """Steps and outputs added, modified and removed. None when there is no earlier note."""
    if old is None:
        return None
    found: Cards = {"added": [], "modified": [], "removed": []}
    for before, now in ((_steps(old), _steps(new)), (_outputs(old), _outputs(new))):
        for key, (title, what) in now.items():
            if key not in before:
                found["added"].append({"id": key, "title": title})
            elif before[key][1] != what:
                found["modified"].append({"id": key, "title": title})
        for key, (title, _) in before.items():
            if key not in now:
                found["removed"].append({"id": key, "title": title})
    return found
