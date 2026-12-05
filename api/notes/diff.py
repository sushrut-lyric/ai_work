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


def _checks(note: Note) -> dict[str, tuple[str, tuple[Any, ...]]]:
    return {c.id: (c.title, (c.on, c.title, " ".join(c.sql.split()))) for c in note.checks}


def cards_changed(old: Note | None, new: Note) -> Cards | None:
    """Steps, outputs and checks added, modified, removed. None when there is no earlier note."""
    if old is None:
        return None
    found: Cards = {"added": [], "modified": [], "removed": []}
    pairs = (
        (_steps(old), _steps(new)),
        (_outputs(old), _outputs(new)),
        (_checks(old), _checks(new)),
    )
    for before, now in pairs:
        for key, (title, what) in now.items():
            if key not in before:
                found["added"].append({"id": key, "title": title})
            elif before[key][1] != what:
                found["modified"].append({"id": key, "title": title})
        for key, (title, _) in before.items():
            if key not in now:
                found["removed"].append({"id": key, "title": title})
    return found
