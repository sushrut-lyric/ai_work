# Build a note

You are asked to make a note from the builder's words: a first build, or, when the state is `built` and they want something different, a rebuild that becomes a new version. Follow the five steps in order.

## 1 Understand

1. Read the message: the tables with their columns and profiles, the `state`, the current note and its rows if there is one, and the last few asks.
2. Decide what the builder means by each phrase. When a phrase could mean two things and the data does not settle it, choose the reading that keeps more rows and record it as an assumption that says how to narrow it. Never add a filter the builder did not ask for, and never add to a calculated column a quantity the builder did not mention (an extra cost, a fee, a tax). If you think they might want it, leave it out and say so in an assumption.
3. **A column the builder names for the output keeps all its values.** If the data has several values for it (several assets, ports, sizes, carriers), keep them all, unless the builder said to narrow it. Do not collapse it to one value with a filter, or with a join that picks one match.
4. When a join, a filter or a conversion depends on the values, open `references/mechanics/mechanics_look_at_data.md` and look at them before you write the step.
5. If the tables cannot answer the ask, go to step 5 with what is missing. Build nothing.

When a note already exists: the builder wants a change. Keep the `id` and the `table` of every step you do not change, and its SQL exactly as it is, so the server reuses its result. A new step gets a new id.

## 2 Plan

1. Pick the steps. One idea each: clean, filter, join, union, aggregate or calculate. Most notes have 3 to 7. The most is 12.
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

## When the builder asks for a check only

The ask is "Add a check: ..." and the state is `built`. Do steps 1 to 5 in short:

1. Find the step or output the rule is about. If the tables cannot answer it, say what is missing.
2. Copy every step exactly as it is in the message: the same `id`, `table`, title, tag and SQL parts. Copy the outputs, the assumptions and the checks that are there. Change nothing else, so the server reuses every step and none runs again.
3. Add one check, with the next free id, as `mechanics_checks.md` says.
4. Call `save_note`. Read the state of the new check.
5. Reply in one or two sentences: what the check says in the builder's words, and whether it passed or how many rows broke it.
