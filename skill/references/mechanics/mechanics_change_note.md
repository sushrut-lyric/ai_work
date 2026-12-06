# Changing a note

`change_note` takes what to put and what to delete, applies it to the draft if one waits or else to the current note, validates the result, runs it, and answers. A card you do not name stays exactly as it is. Call it once for each attempt, with every operation of the change.

## What goes in

Every list is required. Send an empty list for the ones you do not use.

- `say`: one or two sentences, what changed and what was left alone.
- `put_steps`: each item is `{step, after}`. `step` is the whole step, as in a note: `id`, `table`, `title`, `tag`, `parts`. An id that exists is replaced in its place. A new id is put after the step named in `after`, or first when `after` is an empty string.
- `delete_steps`: ids. Their assumptions go with them.
- `put_outputs`, `delete_outputs`: whole outputs, and ids.
- `put_checks`, `delete_checks`: whole checks, and ids. `references/mechanics/mechanics_checks.md` says how to write one.
- `put_assumptions`: `{text, step}` for each choice the builder did not make.

## What comes back

- `ok` true and `draft` true: the draft has run and waits for the builder. The current version is unchanged.
- `ok` true and `draft` false: only checks changed and nothing was waiting, so the new version is current at once.
- `marks`: the ids `added`, `modified` and `deleted` against the current version, and `affected`, the steps you did not change that ran again because their input changed.
- `compared`: for each output in both versions, made by the database: `rows_before`, `rows_after`, `only_before` and `only_after` (rows only one side has, on the common columns), `columns_added`, `columns_removed`, and `same`. Missing when only checks changed.
- `problems` not empty: nothing was kept. Each names where and what, such as an id that is not there to delete, or a step that reads one you deleted. Fix exactly that and call again.
- A step has state `failed`: read its `error`, fix that step, call again. A check has state `failed`: a finding, kept. State `error`: fix its query, as `mechanics_checks.md` says.

## Repairs

At most three repairs. If the third call still fails, stop and say in plain words what is stopping you. No draft is kept from a failed call, and the current version is as it was.

## After a good call

`run_query` reads the steps of the draft by their table names, so you can check them in step 4.
