# SQL for a step

The database is Postgres. A step is one SELECT. The server runs it as `create table <step table> as <your SELECT>`.

## What a step may read

- The uploaded tables, by the name `list_tables` gives.
- The steps before it, by the `table` name of that step.
- Nothing else. Do not put a schema in front of a name (`raw.orders` is refused, `orders` is right).

## What a step may contain

- Exactly one statement. A trailing semicolon is dropped.
- A SELECT. `WITH` and `UNION` are fine. Prefer a separate step to a long `WITH`, so the builder can see it as a card.
- No `INTO`, no `FOR UPDATE`, no INSERT, UPDATE, DELETE, CREATE, DROP or ALTER.
- No functions that start with `pg_` or `lo_`, and not `set_config`, `current_setting`, `dblink` or `query_to_xml`.
- Each column of the result needs a name. Name an expression with `AS`.

## Habits that keep the numbers right

- **Name the columns you want.** `SELECT *` is fine to pass a table through, but the last step before an output lists its columns.
- **Types.** Amounts are `decimal`: cast with `::numeric` and round with `round(x::numeric, 2)`. Dates are `date`. Text is `text`.
- **Joins.** Before a join, check that the key has the same spelling and case on both sides. If one side can have several rows for a key, keep every match unless the builder asked for one row per key. The rows multiply, so say so in an assumption. Do not quietly pick one of the matches: that drops rows without anyone seeing it. When the builder wants one row per key, use an aggregate step.
- **Empty cells are NULL.** `NULL = NULL` is not true. Use `IS NULL`, `IS NOT NULL` and `coalesce`. In a join, NULL keys never match.
- **Text.** `lower`, `upper` and `trim` fix case and stray spaces. `CASE col WHEN 'x' THEN 'y' ELSE col END` fixes a few known spellings.
- **Filter on what the data has.** Look at the distinct values of a column before you filter on one.
- **Do not LIMIT** to make a number come out. A step keeps every row it should.
- **Order.** Rows have no order unless you ask for one. Add `ORDER BY` only in the step that makes an output the builder wants sorted.
- **Currency and units.** When the builder gives a rate or a conversion, use the one they gave. If they did not give one and the tables do not hold one, use a realistic round figure (for pounds to dollars, 1.30), write it into the plain line of the step so it can be read and changed, and record it as an assumption that says it is yours and not from the data.

## Reading the data

`run_query` takes one SELECT and gives back up to 50 rows and the row count. It reads the uploaded tables and, once a note is built, the steps of the current version.
