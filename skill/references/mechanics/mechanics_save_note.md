# Saving a note

`save_note` takes the whole note, validates it, makes a new version, runs every step in Postgres, then every check, and answers. Call it once for each attempt, with the complete note.

## What goes in

- `title`: what the note makes, in plain words.
- `steps`: ids `s1`, `s2` and so on. Each has a `table` (lower snake case, unique), a `title`, a `tag`, and `parts`: the SQL cut into pieces, each piece with a plain line or null. Joined with a new line, the pieces are exactly the SQL of the step. Read `references/templates/template_plain_lines.md` before you cut.
- `outputs`: ids `o1`, `o2`. Each names a step, the output's name, its group, and the columns the builder asked for.
- `assumptions`: one for every choice the builder did not make, each naming its step.
- `checks`: one to six, each on a step or an output. `references/mechanics/mechanics_checks.md` says which to write and how.

## What comes back

- With the state `plan`: `ok` true and `plan` true, every step and check `planned`, no rows. The note is kept as the plan. Nothing ran.
- `ok` is true and every step has state `ran` or `reused`: the note is the current version.
- `problems` is not empty: nothing was kept. Each problem names where and what. Fix exactly that and save again.
- A check has state `failed`: it found rows that break its rule. This is a result, and the note is kept. A check has state `error`: fix its query and save again, as `mechanics_checks.md` says.
- A step has state `failed`: read its `error`. Fix that step and any step that reads it. Use `run_query` to look at the data if the error is not enough. Steps after a failed one have state `skipped`.

## Repairs

At most three repairs. If the third save still fails, stop and say in plain words what is stopping you. Do not save a note you know is wrong.

## After a good save

The steps of the new version can be read by `run_query` by their table names, so you can check them in step 4 of the workflow.
