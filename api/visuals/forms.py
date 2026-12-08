# Adds and removes a note's visuals. No version, no draft, no run: a visual changes no result.
from typing import Any

from api import db, settings
from api.errors import AppError
from api.runs import shown
from api.visuals import store
from api.visuals.drawing import place
from api.visuals.query import Form, problems, tidy

FULL = f"A note keeps at most {settings.MAX_VISUALS} visuals. Remove one to add another."
NOT_HERE = "That visual is not here. It may have been removed."


def add(note_id: str, forms: list[Form]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """The visuals added with their ids, and each form refused with the reason. One bad form never
    stops the others."""
    added: list[dict[str, Any]] = []
    refused: list[dict[str, str]] = []
    with db.connection() as conn:
        kept = store.visuals_of(conn, note_id)
        found = shown.load(conn, note_id)
        for raw in forms:
            form = tidy(raw)
            where = place(conn, note_id, found, form.on)
            why = where if isinstance(where, str) else problems(form, where[2])
            if why is None and len(kept) >= settings.MAX_VISUALS:
                why = FULL
            if why is not None:
                refused.append({"title": form.title, "why": why})
                continue
            made = {"id": _next_id(kept), **form.model_dump()}
            kept.append(made)
            added.append(made)
        store.set_visuals(conn, note_id, kept)
    return added, refused


def remove(note_id: str, visual_id: str) -> dict[str, Any]:
    """Takes one visual off the note and returns its form, so Undo can put it back."""
    with db.connection() as conn:
        kept = store.visuals_of(conn, note_id)
        gone = next((v for v in kept if v["id"] == visual_id), None)
        if gone is None:
            raise AppError("not_found", NOT_HERE)
        store.set_visuals(conn, note_id, [v for v in kept if v["id"] != visual_id])
    return gone


def rename(note_id: str, visual_id: str, title: str) -> str:
    """A visual's name, which nothing reads. Returns the name it had, for Undo."""
    with db.connection() as conn:
        kept = store.visuals_of(conn, note_id)
        found = next((v for v in kept if v["id"] == visual_id), None)
        if found is None:
            raise AppError("not_found", NOT_HERE)
        was = str(found["title"])
        found["title"] = title.strip() or was
        store.set_visuals(conn, note_id, kept)
    return was


def _next_id(kept: list[dict[str, Any]]) -> str:
    numbers = [int(v["id"][1:]) for v in kept if v["id"][1:].isdigit()]
    return f"v{max(numbers, default=0) + 1}"
