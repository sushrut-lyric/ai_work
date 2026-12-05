# Checks

A check says what must be true of a result. It is one SELECT that returns the rows that break the rule. The server runs it after the steps and counts the rows: none means the check passed, any means it failed, and the count is shown on its card. A failed check is a finding for the builder. It never stops a build.

## What goes in

- `id`: `c1`, `c2` and so on.
- `on`: the id of the step or the output it guards. The grain of an output goes on the output. A rule about one step's rows goes on that step.
- `title`: the rule, in plain words, as the builder would say it: "One row per carrier, container and port". Not "check 1", not the SQL.
- `sql`: one SELECT. It reads the uploaded tables and the steps by their table names, with no schema in front. It returns the rows that break the rule, with the columns that let a builder see why. A count by itself is not enough: return the rows or the groups.

## Which checks to write

One to six for a note. Fewer is fine when the ask is small. Write them in this order and stop when the list is useful:

1. **The grain of each output, always.** The columns that should identify a row, grouped, with `HAVING count(*) > 1`. The builder's phrase usually names it: "by port and container" means port and container.
2. **Values that must stay in range.** A cost above zero, a quantity that is not empty, a date inside the period asked for. Only when the asked columns have such a rule.
3. **Rows that must find a match.** A row of one table with no row in the table it was joined to, when the builder would expect a match. Return the groups that are missing (the carrier and the port), not every row.
4. **A key that must not be empty.** A join key or a name that is null in the output.

Do not write a check for a rule you have no reason to believe. Do not write a check that can only pass, such as "the output has columns". Do not write two checks for one rule.

## When the builder asks for a check

The ask is "Add a check: ..." or the same in other words. See the section in the build workflow. Write one check for the rule in the builder's words, on the output or step it is about. Use the number the builder gave, as they gave it.

## What comes back

`save_note` and `change_note` give each check a state:

- `passed`: no row broke the rule.
- `failed`: `rows` rows broke it. This is a result, not an error. Look at the rows with `run_query` before you decide anything. If a step is wrong, fix the step. If the data really is like that, keep the check and say in words which rows and why, with numbers from a tool result.
- `error`: the query did not run and `error` has the database's words. Fix the check and save again. The steps are unchanged, so the server reuses them. A fix counts as one of the three repairs. If it still errors, leave the check as it is: the card says it could not run and shows the words. Tell the builder.

## What a check does not tell you

A passing check means the data has no row that breaks that rule. It does not mean the logic is right. When you report, say what the checks cover, in a sentence. Never say the note is correct because the checks passed.
