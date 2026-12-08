-- Repairs 010 on a database where another note read the shared tables. 010 gave every table to n1;
-- on the deployed database n1 had never been built and n2 read them all, so n2 showed no inputs
-- and could not run again. A table whose note was never built goes to the notes whose runs read
-- it: moved to the first, so its kept runs' views still see it, and copied to any other.
do $$
declare
    t record;
    readers text[];
    reader text;
    fields text;
begin
    select string_agg(quote_ident(column_name), ', ' order by ordinal_position) into fields
    from information_schema.columns
    where table_schema = 'app' and table_name = 'tables' and column_name <> 'note_id';
    for t in
        select tb.note_id, tb.id, tb.name from app.tables tb
        where not tb.gone
          and not exists (select 1 from app.versions v where v.note_id = tb.note_id)
    loop
        select array_agg(distinct r.note_id order by r.note_id) into readers
        from app.runs r
        where r.status = 'ok' and r.inputs ? t.name and r.note_id <> t.note_id
          and not exists (select 1 from app.tables o where o.note_id = r.note_id and o.name = t.name);
        continue when readers is null;
        foreach reader in array readers loop
            execute format('create schema if not exists %I', 'raw_' || reader);
            if reader = readers[1] then
                execute format('alter table %I.%I set schema %I', 'raw_' || t.note_id, t.name, 'raw_' || reader);
            else
                execute format('create table %I.%I as table %I.%I',
                    'raw_' || reader, t.name, 'raw_' || readers[1], t.name);
            end if;
            execute format('insert into app.tables (note_id, %s) select %L, %s from app.tables '
                'where note_id = %L and id = %L', fields, reader, fields, t.note_id, t.id);
        end loop;
        delete from app.tables where note_id = t.note_id and id = t.id;
    end loop;
end $$;
