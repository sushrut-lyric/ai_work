# Each column of a card's table, for Explore: an input's from upload, a step's worked out once.
from typing import Any

from psycopg import sql

from api import db
from api.errors import AppError
from api.runs import shown, store
from api.tables import profile
from api.tables import store as tables

NOT_RUN = "This step has no rows yet. It has not run."
NO_TABLE = "That table is not here. It may have been deleted."


def of_element(note_id: str, element: str) -> list[dict[str, Any]]:
    """An input (t_<name>) or a step or an output of the version the page shows."""
    with db.connection() as conn:
        if element.startswith("t_"):
            found = tables.profiles(conn, note_id).get(element.removeprefix("t_"))
            if found is None:
                raise AppError("not_found", NO_TABLE)
            return found
        picked = shown.for_element(shown.load(conn, note_id), element)
        if picked is None or picked.run_id is None:
            raise AppError("not_found", NOT_RUN)
        step = shown.step_of(picked.note, element)
        ran = store.state_of(conn, picked.run_id)["steps"].get(step)
        if ran is None or ran["state"] not in ("ran", "reused"):
            raise AppError("not_found", NOT_RUN)
        kept = store.profile_of(conn, picked.run_id, step)
        if kept is not None:
            return kept
        relation = sql.Identifier(f"r_{picked.run_id}", ran["table"])
        found = profile.profile(conn, relation, ran["columns"])
        store.set_profile(conn, picked.run_id, step, found)
        return found
