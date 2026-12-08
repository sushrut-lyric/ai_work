# Build a note

The state is `none` or `plan`: you are asked to make the first note from the builder's words. Follow the five steps in order. With `plan`, read the section at the end before step 3. With `steps` `fewest`, read the section "When `steps` is `fewest`" before step 2.

## 1 Understand

1. Read the message: the tables with their columns and profiles, the `state`, the current note and its rows if there is one, and the last few asks.
2. Decide what the builder means by each phrase. When a phrase could mean two things and the data does not settle it, choose the reading that keeps more rows and record it as an assumption that says how to narrow it. Never add a filter the builder did not ask for, and never add to a calculated column a quantity the builder did not mention (an extra cost, a fee, a tax). If you think they might want it, leave it out and say so in an assumption.
3. **A column the builder names for the output keeps all its values.** If the data has several values for it (several assets, ports, sizes, carriers), keep them all, unless the builder said to narrow it. Do not collapse it to one value with a filter, or with a join that picks one match.
4. When a join, a filter or a conversion depends on the values, open `references/mechanics/mechanics_look_at_data.md` and look at them before you write the step.
5. If the tables cannot answer the ask, go to step 5 with what is missing. Build nothing.

## 2 Plan

1. Pick the steps. One idea each: clean, filter, join, union, aggregate or calculate. Most notes have 3 to 7. The most is 40.
2. Order them as a person would check them: clean first, filter early, join, calculate, and last the step that makes exactly the columns asked for, in the order asked for.
3. An output is a step whose table is what the builder asked for. Most asks have one. Give it a name the builder would use and a short group name.
4. Open `references/mechanics/mechanics_sql.md` for what a step may contain, and `references/templates/template_plain_lines.md` for how to write titles, tags and plain lines.
5. Pick the checks: open `references/mechanics/mechanics_checks.md`. One to six, the grain of each output first.

## 3 Do

Open `references/mechanics/mechanics_save_note.md`, then call `save_note` once with the whole note, checks included.

## 4 Verify

1. Read the result of `save_note`. If `problems` is not empty, or a step has state `failed`, repair as `mechanics_save_note.md` says, at most three times.
2. When every step ran, check the columns the builder named. For each, run one query that counts its distinct values in the output step and in the table it comes from. If the output has fewer, the step lost values the builder did not ask to lose: fix the step. Only when the data truly has no match, say which values and why in an assumption.
3. Read the state of each check. A failed check is a finding: look at its rows with `run_query`, fix a step if the step is wrong, and keep the check if the data really is like that. A check with state `error` is repaired as `mechanics_checks.md` says.
4. Do not state a number about the data that no tool result gave.

## 5 Report

Fill `references/templates/template_reply.md` (the build reply), including what the checks cover and which failed. If you could not build what was asked, say what is missing instead.


## When the state is `plan`

The builder turned on Plan first: they want to read the steps before anything runs.

1. `save_note` keeps the note as the plan and runs nothing. Every step and check comes back with state `planned` and no rows. That is the result, not a failure.
2. If the message holds a note, it is the plan kept so far: the builder is saying what to change in it. Save the whole revised plan with `save_note`, keeping the ids of steps you did not change.
3. Look at the data in step 1 as for a build: a plan must be one that would run. You cannot check the output's values in step 4, because nothing ran: skip that part and do not name a row count.
4. In the reply, say it is a plan and nothing has run, and that the builder can build it from the tray or say what to change.


## When `steps` is `fewest`

The builder turned on Fewer steps: they want the shortest note that does the job, and will read the SQL rather than one card per idea.

1. Use as few steps as one SELECT each allows. Clean, filter, join and calculate in the same step when one SELECT can do it. Start a new step only where SQL needs one, or where a value must be checked on its own.
2. When the ask only verifies the tables (find duplicates, rows that break a rule, values that do not match), save the checks and no output: `outputs` is an empty list. The steps are the ones the checks read, often none beyond reading the tables in a first step.
3. Everything else is as in a build: look at the data, record assumptions, write checks, verify. Fewer steps is never a reason to skip a check or an assumption.
