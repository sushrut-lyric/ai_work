# What one ask knows while it runs: the tables, a scratch schema for questions, what was saved.
import time
from dataclasses import dataclass, field
from typing import Any

from api.notes.schema import Note
from api.tables.schema import Table


@dataclass
class Context:
    note_id: str
    ask_id: int
    tables: list[Table]
    profiles: dict[str, list[dict[str, Any]]]
    schema: str  # the scratch schema run_query reads from
    visible: list[str]  # the names run_query may read: the tables and the current steps
    saves: list[dict[str, Any]] = field(default_factory=list)  # what each save_note did
    started: float = field(default_factory=time.monotonic)
    tokens_in: int = 0
    tokens_out: int = 0
    text: str = ""  # the model's last text
    before: Note | None = None  # the current note when the ask began, to say what changed
    state: str = "none"  # none, plan, built or draft: decides the tools offered
    asked: str = ""  # the builder's message: a pasted query is compared only if it is in here
    owns: list[dict[str, Any]] = field(default_factory=list)  # what each compare_with_query found
    visuals: list[dict[str, Any]] = field(default_factory=list)  # visuals save_visuals added
