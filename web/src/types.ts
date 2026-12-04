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

export type InputView = Table & { used: boolean };

export type NoteView = {
  title: string;
  status: "current" | "building";
  inputs: InputView[];
  steps: StepView[];
  outputs: OutputView[];
  assumptions: { text: string; step: string }[];
};

export type Result =
  | {
      changed: true;
      version: number;
      steps: { id: string; state: string; rows: number | null }[];
      outputs: number;
      checks_failed: string[];
      assumptions: { text: string; step: string }[];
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
