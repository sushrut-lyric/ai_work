-- Phase 5 (M18). Tables belong to one note, in a schema of its own, raw_<note> (G4), and a deleted
-- one waits for Undo as gone. A note has a name before it is built (G3). An ask says how many steps
-- the builder wants (G8). The tables there before go to n1, the note that read them.
alter table app.notes add column if not exists title text;
alter table app.asks add column if not exists steps text not null default 'clear';
alter table app.tables add column if not exists note_id text;
alter table app.tables add column if not exists gone boolean not null default false;

do $$
declare
    t record;
begin
    if exists (select 1 from app.tables where note_id is null) then
        insert into app.notes (id) values ('n1') on conflict do nothing;
        create schema if not exists raw_n1;
        for t in select name from app.tables where note_id is null loop
            if to_regclass(format('raw.%I', t.name)) is not null then
                execute format('alter table raw.%I set schema raw_n1', t.name);
            end if;
        end loop;
        update app.tables set note_id = 'n1' where note_id is null;
    end if;
    if not exists (
        select 1 from pg_constraint where conname = 'tables_note_key' and conrelid = 'app.tables'::regclass
    ) then
        alter table app.tables alter column note_id set not null;
        alter table app.tables drop constraint if exists tables_name_key;
        alter table app.tables drop constraint if exists tables_pkey;
        alter table app.tables add constraint tables_note_key primary key (note_id, id);
        alter table app.tables add constraint tables_note_name_key unique (note_id, name);
    end if;
end $$;
