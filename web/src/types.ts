// The shapes the API sends. Keep in step with api/tables/schema.py.
export type Column = { name: string; label: string; type: string };

export type Table = {
  id: string;
  table: string; // the SQL name
  name: string; // what the builder sees
  file: string;
  rows: number;
  columns: Column[];
  hash: string;
};

export type UploadResult = {
  ok: boolean;
  table: Table | null;
  file: string | null;
  reason: string | null;
};

export type RowsView = {
  total: number;
  columns: { name: string; type: string }[];
  rows: (string | null)[][];
};

export type Rejection = { file: string; reason: string };

// The note and the chat. Keep in step with api/notes/view.py, api/notes/schema.py and api/agent/.
export type Tag = "clean" | "filter" | "join" | "union" | "aggregate" | "calculate";
export type StepState = "planned" | "running" | "ran" | "reused" | "failed";
export type Part = { line: string | null; sql: string };

export type StepView = {
  id: string;
  table: string;
  title: string;
  tag: Tag;
  parts: Part[];
  reads: string[]; // ids of the inputs and steps it reads
  run: { state: StepState; rows: number | null; ms: number | null; columns: { name: string; type: string }[]; hash: string | null };
  removed: number; // rows a filter dropped
};

export type OutputView = {
  id: string;
  step: string;
  name: string;
  group: string;
  asked_columns: string[];
  columns: { name: string; type: string; first_seen: string }[];
  missing: string[];
  run: { rows: number | null };
};

export type CheckState = "planned" | "running" | "passed" | "failed" | "error";

export type CheckView = {
  id: string;
  on: string; // id of the step or output it guards
  title: string;
  sql: string;
  reads: string[];
  run: { state: CheckState; rows: number | null; ms: number | null; hash: string | null };
};

export type InputView = Table & { used: boolean };

export type GroupView = {
  id: string;
  name: string;
  steps: string[];
  inputs: string[]; // ids of the tables its steps read
  refs: string[]; // ids of steps of other groups that its steps read
  outputs: string[];
};

export type Edge = { from: string; to: string };

export type NoteView = {
  title: string;
  status: "current" | "building";
  inputs: InputView[];
  steps: StepView[];
  outputs: OutputView[];
  checks: CheckView[];
  groups: GroupView[];
  edges: Edge[];
  assumptions: { text: string; step: string }[];
};

/** One query for an output, from GET /api/notes/{id}/code. */
export type CodeBlock = { output: string; table: string; steps: number; text: string };

export type CardRef = { id: string; title: string };
export type Changed = { added: CardRef[]; modified: CardRef[]; removed: CardRef[] };

export type Result =
  | {
      changed: true;
      version: number;
      steps: { id: string; state: string; rows: number | null }[];
      outputs: number;
      checks_failed: string[];
      checks?: { // absent in a block written before M4
        n: number;
        failed: { id: string; title: string; rows: number }[];
        errored: { id: string; title: string; error: string }[];
      };
      assumptions: { text: string; step: string }[];
      diff: Changed | null; // null on a first build
      reran: number; // steps that ran again though the change did not touch them
    }
  | { changed: false; reason: string };

export type ChatItem = {
  id: number;
  text: string;
  status: "running" | "done" | "failed";
  reply: string | null;
  result: Result | null;
};

export type Busy = { ask_id: number; text: string; status: string };

export type NoteState = {
  note: NoteView | null;
  draft: null; // phase 2
  version: number | null;
  can_undo: boolean;
  stale: boolean;
  busy: Busy | null;
  chat: ChatItem[];
};
