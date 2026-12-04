# The query of an output: the steps it needs, in order, as CTEs, with the plain lines as comments.
from api.notes.code import query_of
from api.notes.schema import Note, Output, Part, Step


def step(sid: str, table: str, parts: list[Part]) -> Step:
    return Step(id=sid, table=table, title=sid, tag="filter", parts=parts)


NOTE = Note(
    title="n",
    steps=[
        step(
            "s1",
            "big",
            [
                Part(line=None, sql="select *\nfrom orders"),
                Part(line="Keep big ones", sql="where amount >= 20"),
            ],
        ),
        step("s2", "unused", [Part(line=None, sql="select * from orders")]),
        step(
            "s3",
            "with_city",
            [Part(line=None, sql="select b.id from big b join customers c using (c)")],
        ),
    ],
    outputs=[Output(id="o1", step="s3", name="Out", group="g", asked_columns=[])],
    checks=[],
    assumptions=[],
)
READS = {"s1": [], "s2": [], "s3": ["s1"]}


def test_only_the_steps_the_output_needs_are_in_the_query() -> None:
    found = query_of(NOTE, "o1", READS)
    assert found["steps"] == 2
    text = str(found["text"])
    assert text.startswith("WITH big AS (") and "unused" not in text


def test_plain_lines_are_comments_and_the_last_step_is_the_main_query() -> None:
    text = str(query_of(NOTE, "o1", READS)["text"])
    assert "  -- Keep big ones\n  where amount >= 20" in text
    assert text.endswith("select b.id from big b join customers c using (c)")


def test_an_output_on_the_first_step_is_a_plain_select() -> None:
    note = NOTE.model_copy(
        update={"outputs": [Output(id="o1", step="s1", name="O", group="g", asked_columns=[])]}
    )
    text = str(query_of(note, "o1", READS)["text"])
    assert text == "select *\nfrom orders\n-- Keep big ones\nwhere amount >= 20"
