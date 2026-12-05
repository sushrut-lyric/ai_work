# What a new version added, changed or deleted, found by id, and what changed inside a step. Pure.
import difflib
from typing import Any

from api.notes.schema import Note, Part

Cards = dict[str, list[dict[str, str]]]


def _steps(note: Note) -> dict[str, tuple[str, tuple[Any, ...]]]:
    return {
        s.id: (
            s.title,
            (s.table, s.title, s.tag, " ".join("\n".join(p.sql for p in s.parts).split())),
        )
        for s in note.steps
    }


def _outputs(note: Note) -> dict[str, tuple[str, tuple[Any, ...]]]:
    return {o.id: (o.name, (o.step, o.name, o.group, tuple(o.asked_columns))) for o in note.outputs}


def _checks(note: Note) -> dict[str, tuple[str, tuple[Any, ...]]]:
    return {c.id: (c.title, (c.on, c.title, " ".join(c.sql.split()))) for c in note.checks}


def marks(base: Note, note: Note) -> dict[str, str]:
    """Card id to added, modified or deleted. A card the same in both is left out.

    Modified means its SQL, title, tag or table differ (for a step), the same rule for outputs
    and checks. Spaces in SQL do not count.
    """
    found: dict[str, str] = {}
    for before, now in (
        (_steps(base), _steps(note)),
        (_outputs(base), _outputs(note)),
        (_checks(base), _checks(note)),
    ):
        for key, (_, what) in now.items():
            if key not in before:
                found[key] = "added"
            elif before[key][1] != what:
                found[key] = "modified"
        found.update({key: "deleted" for key in before if key not in now})
    return found


def cards_changed(old: Note | None, new: Note) -> Cards | None:
    """Steps, outputs and checks added, modified, removed. None when there is no earlier note."""
    if old is None:
        return None
    titles = {
        k: t for f in (_steps, _outputs, _checks) for n in (old, new) for k, (t, _) in f(n).items()
    }
    found: Cards = {"added": [], "modified": [], "removed": []}
    word = {"added": "added", "modified": "modified", "deleted": "removed"}
    for key, mark in marks(old, new).items():
        found[word[mark]].append({"id": key, "title": titles[key]})
    return found


def parts_diff(was: list[Part], now: list[Part]) -> list[dict[str, Any]]:
    """Each part of the new step marked same, added or modified, and the old parts deleted.

    Parts are lined up by their SQL. A modified part keeps what it was in was_line and was_sql.
    """

    def key(p: Part) -> str:
        return " ".join(p.sql.split())

    match = difflib.SequenceMatcher(
        a=[key(p) for p in was], b=[key(p) for p in now], autojunk=False
    )
    out: list[dict[str, Any]] = []
    for op, i1, i2, j1, j2 in match.get_opcodes():
        old, new = was[i1:i2], now[j1:j2]
        if op == "equal":
            out += [_same_or_line(o, n) for o, n in zip(old, new, strict=True)]
            continue
        paired = min(len(old), len(new))
        out += [_modified(o, n) for o, n in zip(old[:paired], new[:paired], strict=True)]
        out += [{"mark": "added", "line": n.line, "sql": n.sql} for n in new[paired:]]
        out += [{"mark": "deleted", "line": o.line, "sql": o.sql} for o in old[paired:]]
    return out


def _same_or_line(old: Part, new: Part) -> dict[str, Any]:
    if old.line == new.line:
        return {"mark": "same", "line": new.line, "sql": new.sql}
    return _modified(old, new)


def _modified(old: Part, new: Part) -> dict[str, Any]:
    return {
        "mark": "modified",
        "line": new.line,
        "sql": new.sql,
        "was_line": old.line,
        "was_sql": old.sql,
    }
