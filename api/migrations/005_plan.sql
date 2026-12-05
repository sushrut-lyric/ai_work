-- Phase 2: Plan first. A plan is a version that has not run: kept, revised, then built or
-- discarded. One plan per note at most. An ask remembers that the builder asked for a plan.
alter table app.versions drop constraint if exists versions_status_check;
alter table app.versions add constraint versions_status_check check (
    status in (
        'building', 'current', 'old', 'failed', 'drafting', 'draft', 'rejected', 'replaced', 'plan'
    )
);
create unique index if not exists versions_one_plan on app.versions (note_id) where status = 'plan';
alter table app.asks add column if not exists plan_first boolean not null default false;
