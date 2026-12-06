# Build a note from the builder's own SQL

The state is `none` and the message holds a SELECT the builder already has. They want it as a note they can read: the same logic, cut into steps, and proof that it gives the same rows. Follow the five steps in order.

## 1 Understand

1. Find the query in the message. It is the builder's, so it is the answer: you do not improve it, fix it or add to it, even where you would write it differently.
2. Read the tables it names, and the columns of each, in the message. If it names a table or a column that is not there, go to step 5 and say which. Build nothing.
3. Read what the query does, part by part: each CTE, each join, each filter, each calculated column. These become the steps.

## 2 Plan

1. Cut the query into steps, one idea each, in the order a person would check them. A CTE is usually one step. The final SELECT may be two or three: the join, the filter, the calculation. Keep every expression as written: the same CASE, the same rounding, the same condition.
2. The last step makes exactly the columns of the query, with its names, in its order. It is the output.
3. Write a plain line for each part as `references/templates/template_plain_lines.md` says. Record as an assumption anything the query decides that the builder may not have meant, such as a fixed rate or a quarter.
4. Pick the checks as `references/mechanics/mechanics_checks.md` says: the grain of the output first.

## 3 Do

1. Open `references/mechanics/mechanics_save_note.md` and call `save_note` with the whole note.
2. When it is ok, call `compare_with_query` with the builder's query exactly as they pasted it, and the id of the output. It runs their query once and compares its rows with the output, row by row.

## 4 Verify

1. If `save_note` has problems or a failed step, repair as `mechanics_save_note.md` says.
2. Read the comparison. If `same` is false, a step does not do what the query does: find it by the rows only one side has, fix it with `save_note`, and compare again. At most three tries.
3. Never say the rows are the same yourself. The server shows the comparison under your reply, and only it says so.

## 5 Report

Fill the build reply in `references/templates/template_reply.md`. Say the note was cut from their query. If the rows still differ after three tries, say which step you could not match, and do not hide it.
