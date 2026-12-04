# Looking at the data with run_query

`run_query` takes one SELECT and gives back up to 50 rows and the total number of rows, or the database's error. It reads the uploaded tables and the steps of the current version, by their table names. It changes nothing.

## Values behind a filter or a join

- The values of a column: `SELECT col, count(*) FROM t GROUP BY col ORDER BY 2 DESC`. Do this before you filter on a column or join on it.
- The spellings on both sides of a join: the distinct values of each key, side by side.
- Empty cells: `SELECT count(*) FROM t WHERE col IS NULL`.

## Rows a step leaves out

A step reads a table and makes a smaller one. To find why:

1. Rows read and rows made: the message gives both for each step of the current run. Rows left out is the first minus the second, for a filter.
2. The rows left out, by reason. Take the condition the step filters on, from its SQL in the note. Group the rows of the table it reads that fail it: `SELECT <column the condition tests>, count(*) FROM <table it reads> WHERE (<condition>) IS NOT TRUE GROUP BY 1 ORDER BY 2 DESC`. Use `IS NOT TRUE`, not `NOT (...)`: an empty cell makes the condition unknown, and `NOT` would hide those rows.
3. For a join that drops rows, the rows with no match: `SELECT count(*) FROM <left> l WHERE NOT EXISTS (SELECT 1 FROM <right> r WHERE r.key = l.key)`.
4. Check that the groups add up to the rows left out. If they do not, the step does more than one thing: look at each condition on its own.

## Distinct values of a column in a step and its source

`SELECT (SELECT count(DISTINCT col) FROM <step table>) AS made, (SELECT count(DISTINCT col) FROM <source table>) AS source`. If `made` is smaller, the step dropped values of that column.
