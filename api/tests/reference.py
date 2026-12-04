# The sample note and its recorded view, read from the spec folders beside the repo. Absent in CI.
import json
from pathlib import Path
from typing import Any

import pytest

NCT = Path(__file__).resolve().parents[3]
BASE_NOTE = NCT / "evals" / "base_note.json"
RECORDED = NCT / "design" / "src" / "recorded.json"


def reference_note() -> dict[str, Any]:
    if not BASE_NOTE.exists():
        pytest.skip("evals/base_note.json is not beside the repo")
    note: dict[str, Any] = json.loads(BASE_NOTE.read_text())
    return note


def recorded() -> dict[str, Any]:
    if not RECORDED.exists():
        pytest.skip("design/src/recorded.json is not beside the repo")
    data: dict[str, Any] = json.loads(RECORDED.read_text())
    return data
