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

## compare_with_query
Only when there is no note yet and the builder pasted their own SELECT, after `save_note` has built the note from it. Takes `sql`, the builder's query exactly as they pasted it (refused if it is not in their message), and `output`, the id of the output to compare. Runs their query once and compares its rows with the output's, row by row, on the columns both have. Answers with `rows_before` (their query), `rows_after` (the output), `only_before`, `only_after`, the columns only one side has, and `same`. Changes nothing.

## save_visuals
Adds charts to Explore, under the page, when the builder asks for one. Takes a list of forms: `on` (an output, step or table id), `title`, `kind` (kpi, bar or pivot), `agg` (count, sum, avg, min or max), `measure`, `by` and `across` (column names, or an empty string where not used). The server writes the query of each by rule. Answers with the ids `added` and the forms `refused`, each with why. Makes no version, no draft and no run: the note does not change.

## read_skill
Opens one file of your instructions and gives back its text. Takes a path under references, as listed in SKILL.md. Open the workflow for the ask first, then the mechanics and template files it names, when it names them. Changes nothing.
