# Versions: the list of every built or accepted version, and making an older one current again.
from typing import Any

from api import db
from api.agent import store as asks
from api.errors import AppError
from api.notes import store as notes
from api.notes.diff import cards_changed
from api.notes.schema import Note, step_sql
from api.runs import runner, schemas, shown
from api.runs import store as runs
from api.runs.validate import reads_of
from api.tables import intake
from api.tables import store as tables_store
from api.tables.schema import Table

NOT_LISTED = "There is no such version of this note."
ALREADY = "That version is current already."
NOTHING_BUILT = "There is nothing built yet. Say what you need first."
WAITS = "A draft or a plan waits. Accept it or reject it first."


def listed(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Newest first. What changed is worked out against the version listed before it. Pure."""
    out, before = [], None
    for r in rows:
        note = Note.model_validate(r["doc"])
        found = cards_changed(before, note)
        changed = {k: len(v) for k, v in found.items()} if found else None
        at = r["at"].isoformat() if hasattr(r["at"], "isoformat") else r["at"]
        current = r["status"] == "current"
        out.append({"n": r["n"], "ask": r["ask"], "at": at, "changed": changed, "current": current})
        before = note
    return out[::-1]


def missing(note: Note, on_hand: set[str], built_on: set[str]) -> list[str]:
    """The uploaded tables the version reads that are gone: it cannot run without them. Pure."""
    own = {s.table for s in note.steps}
    known = on_hand | built_on | own
    read = {t for s in note.steps for t in reads_of(step_sql(s), known - {s.table})}
    read |= {t for c in note.checks for t in reads_of(c.sql.strip().rstrip(";"), known)}
    return sorted(read - on_hand - own)


def versions(note_id: str) -> list[dict[str, Any]]:
    with db.connection() as conn:
        return listed(notes.listed(conn, note_id))


def make_current(note_id: str, n: int) -> dict[str, Any]:
    """Points the note at version n. Its run is reused when it is kept and its tables did not
    change; otherwise it is run first, copying every step that did not change. Nothing is deleted.

    The press is kept as a row of the chat, with no model, so the busy rule and a reload hold.
    """
    with db.connection() as conn:
        found = shown.load(conn, note_id)
        now = shown.pick(found)
        if now is None or now.status != "current":
            raise AppError("busy" if now else "not_found", WAITS if now else NOTHING_BUILT)
        if shown.pick_draft(found) or shown.drafting_run(found):
            raise AppError("busy", WAITS)
        target = next((r for r in notes.listed(conn, note_id) if r["n"] == n), None)
        if target is None:
            raise AppError("not_found", NOT_LISTED)
        if n == now.version:
            raise AppError("not_found", ALREADY)
        note = Note.model_validate(target["doc"])
        on_hand = [intake.as_table(r) for r in tables_store.list_tables(conn, note_id)]
        built_on = _built_on(found, n)
        gone = missing(note, {t.table for t in on_hand}, set(built_on))
        if gone:
            raise AppError("table_missing", _gone_words(n, gone))
        kept = _reusable(found, n, built_on, on_hand)
        ask_id = asks.create(conn, note_id, f"Make version {n} current", [], None, None)
    result = _point(note_id, n, note, now, on_hand, kept, ask_id)
    with db.connection() as conn:
        asks.finish(conn, ask_id, "done" if result["ok"] else "failed", "", result, (0, 0))
    return result


def _point(
    note_id: str,
    n: int,
    note: Note,
    now: shown.Shown,
    on_hand: list[Table],
    kept: bool,
    ask_id: int,
) -> dict[str, Any]:
    result: dict[str, Any] = {"kind": "current", "version": n, "was": now.version}
    try:
        ran = None if kept else runner.run_version(note_id, n, note, on_hand, now.run_id)
    except Exception:
        with db.connection() as conn:
            asks.finish(conn, ask_id, "failed", "", {**result, "ok": False}, (0, 0))
        raise
    if ran is not None and not ran.ok:
        return {**result, "ok": False, "reason": ran.error}
    with db.connection() as conn:
        notes.make_current(conn, note_id, n, undo_to=now.version)
        states = runs.states_of(conn, [ran.run_id]) if ran else {}
    done = [s["state"] for s in states[ran.run_id]["steps"].values()] if ran else []
    if ran:
        schemas.prune(note_id)
    return {**result, "ok": True, "ran": done.count("ran"), "reused": done.count("reused")}


def _built_on(found: shown.Found, n: int) -> dict[str, str]:
    """The tables, by hash, that the latest good run of version n read, kept or not."""
    run = next((r for r in found.runs if r["version"] == n and r["status"] == "ok"), None)
    return dict(run["inputs"]) if run else {}


def _reusable(found: shown.Found, n: int, built_on: dict[str, str], on_hand: list[Table]) -> bool:
    """Its run is still kept and no table it was built on has been replaced since."""
    kept = any(r["version"] == n and r["status"] == "ok" and r["kept"] for r in found.runs)
    now = {t.table: t.hash for t in on_hand}
    return kept and all(now.get(t, h) == h for t, h in built_on.items())


def _gone_words(n: int, gone: list[str]) -> str:
    names = ", ".join(gone)
    return f"Version {n} reads {names}, which has been deleted. Upload it again, then try."
