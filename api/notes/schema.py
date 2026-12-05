# The note as the model writes it, and its JSON schema for save_note (design/poc-contract.json).
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Tag = Literal["clean", "filter", "join", "union", "aggregate", "calculate"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Part(Strict):
    line: str | None = Field(
        description="one plain line for this piece, or null when the piece is glue"
    )
    sql: str


class Step(Strict):
    id: str = Field(
        description="s1, s2, ... Keep the id of a step you change. Give a new step a new id"
    )
    table: str = Field(description="lower snake case, unique in the note")
    title: str = Field(description="what the step does, in plain words")
    tag: Tag
    parts: list[Part] = Field(
        description="the query cut into pieces. Joined by a new line they are the SQL of the step: "
        "one SELECT"
    )


class Output(Strict):
    id: str
    step: str = Field(description="the step whose table is saved")
    name: str
    group: str = Field(description="a short name for the steps that lead to this output")
    asked_columns: list[str] = Field(
        description="the columns the user asked for, as they said them. Empty if they named none"
    )


class Check(Strict):
    id: str
    on: str = Field(description="the id of the step or output it guards")
    title: str = Field(description="what must be true, in plain words")
    sql: str = Field(
        description="one SELECT that returns the rows that break the rule. No rows means passed"
    )


class Assumption(Strict):
    text: str
    step: str


class Note(Strict):
    title: str
    steps: list[Step]
    outputs: list[Output]
    checks: list[Check]
    assumptions: list[Assumption]


def step_sql(step: Step) -> str:
    """The SQL of a step: its parts joined by a new line, without a closing semicolon."""
    return "\n".join(p.sql for p in step.parts).strip().rstrip(";").strip()


def note_json_schema() -> dict[str, Any]:
    return strict_schema(Note)


def strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    """The schema of a model with every reference inlined, as strict tool use wants it."""
    schema = model.model_json_schema()
    definitions = schema.pop("$defs", {})

    def clean(node: Any) -> Any:
        if isinstance(node, list):
            return [clean(x) for x in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return clean(definitions[node["$ref"].split("/")[-1]])
        options = node.get("anyOf")
        if options and {"type": "null"} in options:
            kinds = [o["type"] for o in options]
            kept = {k: v for k, v in node.items() if k not in ("anyOf", "title")}
            return kept | {"type": kinds}
        # "title" is pydantic's label for a type. A field called title is a key of "properties".
        return {
            k: ({name: clean(sub) for name, sub in v.items()} if k == "properties" else clean(v))
            for k, v in node.items()
            if k != "title"
        }

    result: dict[str, Any] = clean(schema)
    return result
