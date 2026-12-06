-- Phase 4: what a run step carries, and the rows it left out, worked out on first need and kept.
-- carries is {column of the step: [table, its name there]}. left_out is the list the Left out tab shows.
alter table app.run_steps add column if not exists carries jsonb;
alter table app.run_steps add column if not exists left_out jsonb;
