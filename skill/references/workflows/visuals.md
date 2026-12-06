# Add a chart

The state is `built` or `draft` and the builder asks to see something as a chart: a number, a bar, a pivot ("show the average cost by carrier as a bar"). A chart goes in Explore, under the page. It changes nothing in the note: no step, no version, no draft. You never call `change_note` for a chart.

## 1 Understand

1. Find the table the chart is on: the output unless the builder names a step or an uploaded table. Its id is `on`: an output id (`o1`), a step id (`s3`) or a table id (`t_` and the table name).
2. Find the columns in the message: a number column to add up, and one or two columns to group by.

## 2 Plan

Pick one form for each chart asked for:

- `kind`: `kpi` for one number, `bar` for one number per value of a column, `pivot` for a number per pair of values of two columns.
- `agg`: `count` (rows), `sum`, `avg`, `min` or `max`.
- `measure`: the number column. An empty string for `count`.
- `by`: the column for a bar or the rows of a pivot. An empty string for a kpi.
- `across`: the second column of a pivot. An empty string otherwise.
- `title`: what the chart shows, in the builder's words, such as "Average cost by carrier".

## 3 Do

Call `save_visuals` once with every form.

## 4 Verify

Read `refused`: each form the table could not draw, and why. Fix the form if a name was wrong and call again. Do not state a number from the chart: the page draws it.

## 5 Report

One or two sentences: what you added and where it is (under the page, in Explore). Say that the note did not change.
