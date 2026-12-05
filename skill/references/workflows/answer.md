# Answer a question

The state is `built` or `draft` and the builder asks about the note or its data: why rows drop at a step, where a column comes from, how many rows have a property. A question changes nothing. You do not call `change_note`.

## 1 Understand

1. Read what is asked. Find the step or table it names in the note: match by the step's title, then by its table name. If two steps could match, take the closest title and say which you took.
2. The message gives the rows each step made in the current run. Those are facts from the server and you may quote them.
3. If the question needs data the tables do not hold, go to step 5 and say what is missing.

## 2 Plan

Decide which numbers you need, before you query. For "why do rows drop at a step", you need the rows the step read, the rows it made, and the rows it left out grouped by the reason. Open `references/mechanics/mechanics_look_at_data.md` for the shape of each query.

## 3 Do

Call `run_query` for each number. It reads the uploaded tables and the steps of the current version, or of the draft when one waits, by their table names. One query can answer more than one number.

## 4 Verify

Every number in your answer is in a tool result of this ask or in the rows the message gives. If a query failed, fix it and run it again. If the numbers do not add up (rows read minus rows made is not the rows left out), look again before you answer.

## 5 Report

Fill the answer shape in `references/templates/template_reply.md`. Do not say the note changed, and do not offer to change it unless the builder asked for a change.
