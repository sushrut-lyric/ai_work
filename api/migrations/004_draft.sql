-- Phase 2: a change is a draft. Drafting while it runs, draft while it waits, then current,
-- rejected by the builder, or replaced by a newer draft. One draft per note at most.
alter table app.versions drop constraint if exists versions_status_check;
alter table app.versions add constraint versions_status_check check (
    status in ('building', 'current', 'old', 'failed', 'drafting', 'draft', 'rejected', 'replaced')
);
create unique index if not exists versions_one_draft on app.versions (note_id) where status = 'draft';
