-- One row for each uploaded table. The rows themselves live in raw.<name>.
create table if not exists app.tables (
    id         text primary key,
    name       text not null unique,
    label      text not null,
    file_name  text not null,
    sha256     text not null,
    rows       integer not null,
    columns    jsonb not null,
    profile    jsonb not null,
    created_at timestamptz not null default now()
);
