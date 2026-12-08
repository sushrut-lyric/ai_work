# Every SQL statement on app.runs, app.run_steps and app.run_checks.
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from api import settings


def create_run(
    conn: psycopg.Connection[Any],
    note_id: str,
    version_n: int,
    inputs: dict[str, str],
    steps: list[tuple[str, str, list[str]]],
    checks: list[tuple[str, list[str]]],
) -> int:
    """A run with every step and check planned, so the page can draw the build before it starts."""
    row = conn.execute(
        "insert into app.runs (note_id, version_n, inputs) values (%s, %s, %s) returning id",
        (note_id, version_n, Jsonb(inputs)),
    ).fetchone()
    assert row is not None
    run_id = int(row[0])
    for step_id, table, reads in steps:
        conn.execute(
            "insert into app.run_steps (run_id, step_id, table_name, state, reads) "
            "values (%s, %s, %s, 'planned', %s)",
            (run_id, step_id, table, Jsonb(reads)),
        )
    for check_id, reads in checks:
        conn.execute(
            "insert into app.run_checks (run_id, check_id, state, reads) "
            "values (%s, %s, 'planned', %s)",
            (run_id, check_id, Jsonb(reads)),
        )
    return run_id


def mark_step(
    conn: psycopg.Connection[Any],
    run_id: int,
    step_id: str,
    state: str,
    digest: str | None = None,
    result: dict[str, Any] | None = None,
    error: str | None = None,
) -> None:
    result = result or {}
    conn.execute(
        "update app.run_steps set state = %s, hash = coalesce(%s, hash), rows = %s, ms = %s, "
        "columns = %s, error = %s where run_id = %s and step_id = %s",
        (
            state,
            digest,
            result.get("rows"),
            result.get("ms"),
            Jsonb(result["columns"]) if "columns" in result else None,
            error,
            run_id,
            step_id,
        ),
    )


def mark_check(
    conn: psycopg.Connection[Any],
    run_id: int,
    check_id: str,
    state: str,
    digest: str | None = None,
    rows: int | None = None,
    ms: int | None = None,
    error: str | None = None,
) -> None:
    conn.execute(
        "update app.run_checks set state = %s, hash = coalesce(%s, hash), rows = %s, ms = %s, "
        "error = %s where run_id = %s and check_id = %s",
        (state, digest, rows, ms, error, run_id, check_id),
    )


def finish(conn: psycopg.Connection[Any], run_id: int, status: str, error: str | None) -> None:
    conn.execute(
        "update app.runs set status = %s, error = %s, finished_at = now() where id = %s",
        (status, error, run_id),
    )


def state_of(conn: psycopg.Connection[Any], run_id: int) -> dict[str, Any]:
    """What the page and the model are told about a run: {"steps": {...}, "checks": {...}}."""
    return states_of(conn, [run_id])[run_id]


def states_of(conn: psycopg.Connection[Any], run_ids: list[int]) -> dict[int, dict[str, Any]]:
    """The state of several runs in two queries, by run id."""
    found: dict[int, dict[str, Any]] = {i: {"steps": {}, "checks": {}} for i in run_ids}
    steps = conn.execute(
        "select run_id, step_id, table_name, hash, state, rows, ms, columns, reads, error "
        "from app.run_steps where run_id = any(%s)",
        (run_ids,),
    ).fetchall()
    checks = conn.execute(
        "select run_id, check_id, hash, state, rows, ms, reads, error "
        "from app.run_checks where run_id = any(%s)",
        (run_ids,),
    ).fetchall()
    for r in steps:
        found[r[0]]["steps"][r[1]] = dict(zip(STEP_KEYS, r[2:], strict=True))
    for r in checks:
        found[r[0]]["checks"][r[1]] = dict(zip(CHECK_KEYS, r[2:], strict=True))
    return found


STEP_KEYS = ("table", "hash", "state", "rows", "ms", "columns", "reads", "error")
CHECK_KEYS = ("hash", "state", "rows", "ms", "reads", "error")


def runs_of(conn: psycopg.Connection[Any], note_id: str) -> list[dict[str, Any]]:
    """Every run of the note, newest first, and whether its schema is still kept."""
    found = conn.execute(
        "select r.id, r.version_n, r.status, r.inputs, s.oid is not null, r.compare "
        "from app.runs r "
        "left join pg_namespace s on s.nspname = 'r_' || r.id "
        "where r.note_id = %s order by r.id desc",
        (note_id,),
    ).fetchall()
    keys = ("id", "version", "status", "inputs", "kept", "compare")
    return [dict(zip(keys, r, strict=True)) for r in found]


def run_of_current(conn: psycopg.Connection[Any], note_id: str) -> int | None:
    """The latest good run of the current version of the note."""
    row = conn.execute(
        "select r.id from app.runs r join app.notes n on n.id = r.note_id "
        "where n.id = %s and r.version_n = n.current_version and r.status = 'ok' "
        "order by r.id desc limit 1",
        (note_id,),
    ).fetchone()
    return int(row[0]) if row else None


def kept_run_of(conn: psycopg.Connection[Any], note_id: str, version_n: int) -> int | None:
    """The latest good run of a version, if its schema has not been dropped."""
    row = conn.execute(
        "select r.id from app.runs r join pg_namespace s on s.nspname = 'r_' || r.id "
        "where r.note_id = %s and r.version_n = %s and r.status = 'ok' order by r.id desc limit 1",
        (note_id, version_n),
    ).fetchone()
    return int(row[0]) if row else None


def tables_by_hash(conn: psycopg.Connection[Any], run_id: int) -> dict[str, str]:
    """For a run: the table each step hash was made in, for steps that made one."""
    found = conn.execute(
        "select hash, table_name from app.run_steps "
        "where run_id = %s and state in ('ran', 'reused') and hash is not null",
        (run_id,),
    ).fetchall()
    return {h: t for h, t in found}


VERSION_RUNS = (
    "app.runs r join app.versions v on v.note_id = r.note_id and v.n = r.version_n "
    "where r.note_id = %s and r.status = 'ok'"
)


def stale_run_ids(conn: psycopg.Connection[Any], note_id: str) -> list[int]:
    """Runs whose schema is no longer needed: all but the draft's, the latest good ones, and the
    one Undo goes back to, which after an Undo and a new change is not among the latest."""
    found = conn.execute(
        "select id from app.runs where note_id = %s and status <> 'running' and id not in ("
        f"select r.id from {VERSION_RUNS} and v.status = 'draft' union all "
        f"select r.id from {VERSION_RUNS} and v.n = "
        "(select undo_to from app.notes where id = %s) union all ("
        f"select r.id from {VERSION_RUNS} and v.status in ('current', 'old') "
        "order by r.id desc limit %s))",
        (note_id, note_id, note_id, note_id, note_id, settings.KEPT_RUNS),
    ).fetchall()
    return [int(r[0]) for r in found]


def unread_input_views(conn: psycopg.Connection[Any]) -> list[tuple[str, str]]:
    """Views in run schemas onto uploaded tables that no step or check of that run reads.

    Runs made before 5 Dec viewed every table. Step copies are tables, so only inputs are views.
    """
    found = conn.execute(
        "select n.nspname, c.relname from pg_class c "
        "join pg_namespace n on n.oid = c.relnamespace "
        "join app.runs r on n.nspname = 'r_' || r.id "
        "where c.relkind = 'v' and c.relname in (select name from app.tables) "
        "and not exists (select 1 from app.run_steps s "
        "where s.run_id = r.id and (s.reads ? c.relname or s.table_name = c.relname)) "
        "and not exists (select 1 from app.run_checks k "
        "where k.run_id = r.id and k.reads ? c.relname)"
    ).fetchall()
    return [(schema, view) for schema, view in found]


def interrupt_running(conn: psycopg.Connection[Any]) -> list[int]:
    """At startup: a run still marked running did not finish. Returns the ids to clean up."""
    found = conn.execute(
        "update app.runs set status = 'interrupted', finished_at = now() "
        "where status = 'running' returning id"
    ).fetchall()
    return [int(r[0]) for r in found]


def delete_of(conn: psycopg.Connection[Any], note_id: str) -> list[str]:
    """The runs of a note being deleted, and the schemas left to drop."""
    found = conn.execute("delete from app.runs where note_id = %s returning id", (note_id,))
    return [f"r_{r[0]}" for r in found.fetchall()]


def versions_of_runs(conn: psycopg.Connection[Any], run_ids: list[int]) -> list[int]:
    """The versions these runs are of, lowest first: what holds a table that cannot be deleted."""
    found = conn.execute(
        "select distinct version_n from app.runs where id = any(%s) order by 1", (run_ids,)
    ).fetchall()
    return [int(r[0]) for r in found]


def running_reads(conn: psycopg.Connection[Any], note_id: str, table: str) -> bool:
    """A run of the note going right now reads the table, so it cannot be replaced under it."""
    row = conn.execute(
        "select 1 from app.runs r where r.note_id = %s and r.status = 'running' and exists ("
        "select 1 from app.run_steps s where s.run_id = r.id and s.reads ? %s) limit 1",
        (note_id, table),
    ).fetchone()
    return row is not None


def profile_of(conn: psycopg.Connection[Any], run_id: int, step_id: str) -> list[Any] | None:
    """The kept profile of a step's table in a run, or None before its first open."""
    row = conn.execute(
        "select profile from app.run_steps where run_id = %s and step_id = %s", (run_id, step_id)
    ).fetchone()
    return row[0] if row else None


def set_profile(conn: psycopg.Connection[Any], run_id: int, step_id: str, found: list[Any]) -> None:
    conn.execute(
        "update app.run_steps set profile = %s where run_id = %s and step_id = %s",
        (Jsonb(found), run_id, step_id),
    )
