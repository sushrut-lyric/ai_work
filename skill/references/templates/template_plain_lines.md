# Titles, tags and plain lines

The builder cannot read SQL. They read the title of each step and, when they open it, one plain line for each piece of the SQL. Write for a person who knows the business, not the database.

## The title of a step

What the step does, in plain words, as an action. Under about 8 words.

- Good: `Keep this quarter's dry rates`, `Match rates to containers`, `Fix carrier spellings`.
- Bad: `Filter`, `Step 2`, `Join table a to table b`, `Final output`.

## The tag

One of `clean`, `filter`, `join`, `union`, `aggregate`, `calculate`. Pick the one idea of the step.

- `clean`: rename, retype, trim, fix spellings.
- `filter`: keep or drop rows.
- `join`: bring in columns from another table.
- `union`: stack tables with the same columns.
- `aggregate`: group and total, count or average.
- `calculate`: make a new column from others (a conversion, a difference, a ratio). The last step that shapes the output is usually this.

## The parts

Cut the SQL of a step into pieces, in order. Joined with a new line, the pieces must be exactly the SQL of the step. Do not leave anything out and do not add anything.

- A piece that does something a builder would recognise gets a **line**: one plain sentence in the present tense. `Keep rates for the quarter 2026Q2`. `Rename two carriers to the names the rates use`. `Convert pounds to dollars at 1.27`.
- A piece that is glue (`SELECT`, `FROM x`, a closing `GROUP BY` the builder does not need to read) gets `line: null`.
- Cut by meaning: one piece for one filter condition, one join condition, one calculated column. Do not make a piece for every line of SQL.
- A line says what the piece does to the rows or columns, not how. Good: `Drop rows with no carrier`. Bad: `Adds a WHERE clause on carrier`.
- Put a number in a line only if it is in the SQL (a rate, a year, a threshold). Never put a row count in a line.

## Example

Title: `Keep this quarter's dry rates`, tag `filter`.

| line | sql |
| --- | --- |
| null | `SELECT *\nFROM ocean_freight_rates` |
| Keep rates for the quarter 2026Q2 | `WHERE atd_quarter = '2026Q2'` |
| Keep dry containers only | `  AND cargo_type = 'DRY'` |
| Drop rows with no carrier | `  AND carrier IS NOT NULL` |

## An assumption

One sentence each, about a choice the builder did not make, and the step it belongs to. `This quarter is 2026Q2, the latest in the rates.` `Pounds are converted at 1.27 dollars, the rate in the ask.`
