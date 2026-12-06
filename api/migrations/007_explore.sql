-- Phase 3: Explore. A run step's profile, worked out on first open and kept, and the visuals of a note.
-- visuals is a list of forms {id, on, title, kind, agg, measure, by, across}, outside the versions.
alter table app.run_steps add column if not exists profile jsonb;
alter table app.notes add column if not exists visuals jsonb not null default '[]'::jsonb;
