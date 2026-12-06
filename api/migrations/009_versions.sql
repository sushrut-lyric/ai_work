-- Phase 4: Undo after Make current goes back to the version you were on, not the one numbered below.
-- Read only while current_version = undo_from. Undo clears both.
alter table app.notes add column if not exists undo_from int;
alter table app.notes add column if not exists undo_to int;
