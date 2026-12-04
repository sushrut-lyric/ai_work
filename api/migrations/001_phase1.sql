-- Schemas and the role generated SQL runs as. Safe to run on every start.
create schema if not exists app;
create schema if not exists raw;

do $$
begin
    if not exists (select from pg_roles where rolname = 'sql_runner') then
        create role sql_runner nologin;
    end if;
end
$$;

-- The app switches to sql_runner inside a transaction, so it must be allowed to.
grant sql_runner to current_user;
