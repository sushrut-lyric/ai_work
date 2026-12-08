# Change a note

The state is `built` or `draft` and the builder wants something different: another value in a filter, a step added or taken out, a column more, a check. You change the note with `change_note`: only what is asked, by id. The server runs the change as a **draft** beside the current version, and the builder accepts or rejects it. When the state is `draft`, the message holds the draft too, and a change applies to the draft: the builder is refining it. Follow the five steps in order.

## 1 Understand

1. Read the message: the current note and its rows, the draft and its rows if one waits, and what the builder attached with @. Something attached is what the builder means: a step, one line of a step (with its SQL), a check or a group. Start there.
2. Find every step the change touches. Match the builder's words to step titles first, then table names. If a filter value or a column is named, find the part of the SQL that holds it.
3. When the change depends on values (a quarter, a code, a spelling), look at them with `run_query` before you write. Open `references/mechanics/mechanics_look_at_data.md` if you need the shape of the query.
4. If the tables cannot give what is asked, go to step 5 and say what is missing. Change nothing.

## 2 Plan

1. **The fewest operations.** Change the step that holds the thing asked about, and nothing else. With `steps` `fewest`, something new goes into the step it follows when one SELECT can do both, rather than a new step; never merge steps the builder did not ask about. Steps after it run again by themselves when their input changes: do not put them unless their SQL must change.
2. Keep the `id` and the `table` of every step you change. A new step gets a new id, the next free one, and an `after`: the id of the step it follows.
3. A step you delete: fix or delete, in the same call, every step, output and check that reads it.
4. Inside a step you change, keep every part you do not need to touch exactly as it is, word for word, plain line included. Change the part that holds the value, and its plain line so it says the new value.
5. A choice the builder did not make goes in `put_assumptions`, on its step.
6. When the change makes a rule worth guarding, add a check. Open `references/mechanics/mechanics_checks.md`.

## 3 Do

Open `references/mechanics/mechanics_change_note.md`, then call `change_note` once with every operation.

## 4 Verify

1. Read the result. If `problems` is not empty, or a step has state `failed`, repair as `mechanics_change_note.md` says, at most three times.
2. Read `marks`: only what you meant to change is in `added`, `modified` or `deleted`. If something else is there, you changed it by mistake: put it back as it was.
3. When a column the builder named is in the output, count its distinct values in the output step with `run_query`, as in a build. A change must not lose values the builder did not ask to lose.
4. Read the state of each check. A check that passed before and fails now is the first thing to say.
5. Read `compared`: for each output, the database's comparison of the draft with the current version, row by row. When the builder asked to keep the result the same and an output is not `same`, the change is wrong: repair it, within the three tries. Never say the result is the same yourself: the page shows the comparison, and only it says so.

## 5 Report

Fill "After a change" in `references/templates/template_reply.md`. Do not say the change is applied: it is a draft until the builder accepts it. A change to checks alone is a draft too.

## When the builder asks for a check only

The ask is "Add a check: ..." Find the step or output the rule is about, write one check with the next free id as `mechanics_checks.md` says, and call `change_note` with it in `put_checks` and every other list empty. No step runs again. The check comes back as a draft, like any change: the builder sees it marked and accepts or rejects it. Reply as "After a check only" says.

## When the ask comes from a card's menu

The page pre-fills these asks and attaches the card. Each is a change like any other, and comes back as a draft.

- **"Add a step after ... that ..."**: one new step with the next free id, `after` the attached step. If a step read the attached step's table and should now read the new one, change that step too, and only the part that names the table.
- **"Add an output: ..."**: a new output, and the steps it needs, after the steps of the attached group. Reuse a step that already makes what is needed rather than writing it twice. When the builder pastes or lists columns, the output has exactly those columns, named as they wrote them, in their order, and `asked_columns` lists them. Never invent a column: one that no table has is left out of the SQL, still listed in `asked_columns`, and named in an assumption as having no source. The page shows it as "no source".
- **"Delete the step ..."**: delete it, and in the same call fix or delete every step, output and check that reads it. Say in an assumption what you rewired.
- **"Stop saving the output ..."**: delete the output. Its step stays if another step, output or check reads it; else delete the step too.
- **"Change this check so that ..."**: put the check with the same id and a new `title` and `sql`. Nothing else changes, and it comes back as a draft.
- **"Change this: "<an assumption>". Instead, ..."**: the attached step is where the assumption lives. Change the part of it that holds the choice, and replace the assumption with one that says the new choice.
