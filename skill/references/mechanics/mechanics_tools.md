# The tools

## list_tables
The uploaded tables: for each, its name, its row count and its columns with their types. Takes nothing. Changes nothing.

## describe_table
One table in detail: for each column the number of empty cells, the number of distinct values, the smallest and largest value and the most common values, and a few sample rows. Takes the name of the table. Changes nothing.

## run_query
Runs one read-only SELECT and gives back up to 50 rows and the total number of rows, or the database's error. It reads the uploaded tables and the steps of the current version, and of a note you just saved, by table name. Use it to look at values before writing a step, to check a result, and to answer a question. Changes nothing.

## save_note
Saves the whole note: validates it, makes a new version, runs every step in Postgres, then every check, and answers with the problems, or the state and the rows of each step and each check. If it is not ok, nothing is kept and you fix the note and call it again. Call it once per attempt, with the complete note.

## read_skill
Opens one file of your instructions and gives back its text. Takes a path under references, as listed in SKILL.md. Open the workflow for the ask first, then the mechanics and template files it names, when it names them. Changes nothing.
