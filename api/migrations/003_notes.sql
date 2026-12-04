-- The note, its versions, the runs of a version and what the agent did about each ask.
create table if not exists app.notes (
    id              text primary key,
    current_version integer,
    created_at      timestamptz not null default now()
);

create table if not exists app.asks (
    id            bigint generated always as identity primary key,
    note_id       text not null references app.notes (id),
    text          text not null,
    attached      jsonb not null default '[]',
    status        text not null default 'running' check (status in ('running', 'done', 'failed')),
    reply         text,
    result        jsonb,
    events        jsonb not null default '[]',
    model         text not null,
    skill_version text not null,
    tokens_in     integer not null default 0,
    tokens_out    integer not null default 0,
    started_at    timestamptz not null default now(),
    finished_at   timestamptz
);

create table if not exists app.versions (
    note_id    text not null references app.notes (id),
    n          integer not null,
    doc        jsonb not null,
    status     text not null check (status in ('building', 'current', 'old', 'failed')),
    ask_id     bigint references app.asks (id),
    created_at timestamptz not null default now(),
    primary key (note_id, n)
);

create table if not exists app.runs (
    id          bigint generated always as identity primary key,
    note_id     text not null references app.notes (id),
    version_n   integer not null,
    status      text not null default 'running' check (status in ('running', 'ok', 'failed', 'interrupted')),
    inputs      jsonb not null,
    started_at  timestamptz not null default now(),
    finished_at timestamptz,
    error       text
);

create table if not exists app.run_steps (
    run_id     bigint not null references app.runs (id) on delete cascade,
    step_id    text not null,
    table_name text not null,
    hash       text,
    state      text not null check (state in ('planned', 'running', 'ran', 'reused', 'failed')),
    rows       integer,
    ms         integer,
    columns    jsonb,
    reads      jsonb not null,
    error      text,
    primary key (run_id, step_id)
);

create table if not exists app.run_checks (
    run_id   bigint not null references app.runs (id) on delete cascade,
    check_id text not null,
    hash     text,
    state    text not null check (state in ('planned', 'running', 'passed', 'failed', 'error')),
    rows     integer,
    ms       integer,
    reads    jsonb not null,
    error    text,
    primary key (run_id, check_id)
);

-- One ask at a time for a note: a second one while one runs is refused.
create unique index if not exists asks_one_running on app.asks (note_id) where status = 'running';
