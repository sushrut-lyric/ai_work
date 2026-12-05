# The tools

## list_tables
The uploaded tables: for each, its name, its row count and its columns with their types. Takes nothing. Changes nothing.

## describe_table
One table in detail: for each column the number of empty cells, the number of distinct values, the smallest and largest value and the most common values, and a few sample rows. Takes the name of the table. Changes nothing.

## run_query
Runs one read-only SELECT and gives back up to 50 rows and the total number of rows, or the database's error. It reads the uploaded tables and the steps of the current version, of the draft when one waits, and of a note you just saved or changed, by table name. Use it to look at values before writing a step, to check a result, and to answer a question. Changes nothing.

## save_note
Only when there is no note yet. Saves the whole note: validates it, makes a new version, runs every step in Postgres, then every check, and answers with the problems, or the state and the rows of each step and each check. If it is not ok, nothing is kept and you fix the note and call it again. In the state `plan` it keeps the note as the plan and runs nothing: every step and check comes back planned. Call it once per attempt, with the complete note.

## change_note
Changes a built note: the steps, outputs, checks and assumptions to put, whole, and the ids to delete. Every card not named stays exactly as it is. It applies to the draft if one waits, else to the current note, validates, runs only what changed and what reads it, and answers with the problems, or the state and rows of each step and check, and the marks: what was added, modified and deleted. The result is a draft the builder accepts or rejects. A change to checks alone, with no draft waiting, is current at once. Call it once per attempt, with every operation.

## read_skill
Opens one file of your instructions and gives back its text. Takes a path under references, as listed in SKILL.md. Open the workflow for the ask first, then the mechanics and template files it names, when it names them. Changes nothing.
