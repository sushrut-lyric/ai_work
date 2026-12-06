-- Phase 3: a run compared with the one before it, output by output, and Run as a row of the chat.
-- compare is {with, against: run id, outputs: {output id: {...}}}, written once the run is done.
alter table app.runs add column if not exists compare jsonb;
-- Run is a builder action with no model call, kept in the chat like an ask.
alter table app.asks alter column model drop not null;
alter table app.asks alter column skill_version drop not null;
