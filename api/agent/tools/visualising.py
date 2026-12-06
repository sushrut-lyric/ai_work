# The save_visuals tool: a chart the builder asked for, added to Explore. No version, draft or run.
from typing import Any

from pydantic import ValidationError

from api.agent.tools.context import Context
from api.visuals import forms
from api.visuals.query import Form

Reply = dict[str, Any]


def save_visuals(ctx: Context, args: Reply) -> Reply:
    try:
        asked = [Form.model_validate(v) for v in args.get("visuals", [])]
    except ValidationError as failure:
        return {"error": failure.errors()[0]["msg"]}
    added, refused = forms.add(ctx.note_id, asked)
    ctx.visuals += [{k: v[k] for k in ("id", "title", "kind", "on")} for v in added]
    return {"added": [v["id"] for v in added], "refused": refused}
