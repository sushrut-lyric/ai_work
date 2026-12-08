// The shapes the API sends. Keep in step with api/tables/schema.py.
type Column = { name: string; label: string; type: string };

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
  replaced: boolean; // a table of this name was there: these rows replace it
};

export type RowsView = {
  total: number;
  columns: { name: string; type: string }[];
  rows: (string | null)[][];
};

export type Rejection = { file: string; reason: string };

// The note and the chat. Keep in step with api/notes/view.py, api/notes/schema.py and api/agent/.
export type Tag = "clean" | "filter" | "join" | "union" | "aggregate" | "calculate";
type StepState = "planned" | "running" | "ran" | "reused" | "failed";
type Part = { line: string | null; sql: string };

/** Phase 2. What a draft does to a card, worked out by the server against the current version. */
export type Mark = "added" | "modified" | "deleted";
export type PartDiff = Part & { mark: "same" | Mark; was_line?: string | null; was_sql?: string };
export type Counts = { added: number; modified: number; deleted: number; affected: number };

export type StepView = {
  id: string;
  table: string;
  title: string;
  tag: Tag;
  parts: Part[];
  reads: string[]; // ids of the inputs and steps it reads
  run: { state: StepState; rows: number | null; ms: number | null; columns: { name: string; type: string }[]; hash: string | null };
  removed: number; // rows a filter dropped
  mark: Mark | null;
  // a modified step: its rows, title and parts before. A step whose input changed: its rows before
  was: { rows: number | null; title?: string; parts?: PartDiff[] } | null;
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
  mark: Mark | null;
  was: { rows: number | null } | null;
  compare: Compare | null; // a draft against now, or a Run against the last run
};

/** Made by the database: EXCEPT ALL both ways on the common columns (api/compare/compare.py). */
export type Compare = {
  with: "now" | "the last run";
  rows_before: number;
  rows_after: number;
  only_before: number;
  only_after: number;
  columns_added: string[];
  columns_removed: string[];
  same: boolean;
};

type CheckState = "planned" | "running" | "passed" | "failed" | "error";

export type CheckView = {
  id: string;
  on: string; // id of the step, output or table it guards
  at: string | null; // the step it sits beside: for a check on a table, the first step that reads it (G12)
  title: string;
  sql: string;
  reads: string[];
  run: { state: CheckState; rows: number | null; ms: number | null; hash: string | null };
  mark: Mark | null;
  was: { state: CheckState; rows: number | null } | null;
};

export type InputView = Table & { used: boolean; read_by: string[] }; // read_by: the steps and checks that read it (G5)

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
  status: "current" | "building" | "draft" | "plan";
  inputs: InputView[];
  steps: StepView[];
  outputs: OutputView[];
  checks: CheckView[];
  groups: GroupView[];
  edges: Edge[];
  assumptions: { text: string; step: string }[];
  counts: Counts | null; // a draft only
};

/** What the builder points at with @. The server is told the type and id, and finds the SQL. */
export type Attached = { key: string; type: "step" | "output" | "check" | "input" | "group" | "line" | "visual"; id: string; label: string };

/** One query for an output, from GET /api/notes/{id}/code. */
export type CodeBlock = { output: string; table: string; steps: number; text: string };

export type CardRef = { id: string; title: string };
export type Changed = { added: CardRef[]; modified: CardRef[]; removed: CardRef[] };

export type Result =
  | {
      changed: true;
      draft?: boolean; // the change waits as a draft. Absent before M6
      plan?: boolean; // kept as a plan: nothing ran. Absent before M8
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
      own?: Own | null; // built from a pasted query: the comparison with it. Absent before M11
      visuals?: VisualMade[];
    }
  | { changed: false; reason: string; visuals?: VisualMade[] };

/** A pasted query compared with the output built from it (api/agent/tools/own_query.py). */
export type Own = { output: string; rows_before: number; rows_after: number; only_before: number; only_after: number; same: boolean };
export type VisualMade = { id: string; title: string; kind: string; on: string };

/** Explore: one column of a table, as api/tables/profile.py describes it. */
export type ColumnProfile = {
  name: string;
  type: string;
  rows: number;
  nulls: number;
  distinct: number;
  min: string | null;
  max: string | null;
  top: [string, number][];
};
/** A visual's small form (api/visuals/query.py). measure, by and across are null when not used. */
export type VisualForm = { on: string; title: string; kind: "kpi" | "bar" | "pivot"; agg: string; measure: string | null; by: string | null; across: string | null };
/** A visual with its rows, or ok false and why its table or column is gone (api/visuals/drawing.py). */
export type Visual = VisualForm & { id: string; ok: boolean; why: string | null; rows: (string | number | null)[][] };

/** One version in the header's list (api/changes/versions.py). changed is null for the first. */
export type VersionItem = {
  n: number;
  ask: string | null;
  at: string;
  changed: { added: number; modified: number; removed: number } | null;
  current: boolean;
};
/** Make current, written by the server (api/changes/versions.py). ran and reused are 0 when its run was kept. */
export type Current = {
  kind: "current";
  ok: boolean;
  version: number;
  was: number;
  ran?: number;
  reused?: number;
  reason?: string | null;
};

/** A press of Run, written by the server (api/compare/rerun.py). */
export type Ran = {
  kind: "ran";
  ok: boolean;
  reason?: string | null;
  ran?: number;
  reused?: number;
  moved?: Moved[];
};
export type Moved = {
  id: string;
  kind: "check" | "output" | "step";
  title: string;
  warn: boolean;
  now?: { state?: string; rows: number | null };
  was?: { state?: string; rows: number | null };
  compare?: Compare;
};

export type ChatItem = {
  id: number;
  text: string;
  attached: Attached[];
  status: "running" | "done" | "failed";
  reply: string | null;
  result: Result | Ran | Current | null;
  // for an ask that made a draft, the status of its version: draft (waiting), current or old
  // (accepted), rejected, replaced
  draft: string | null;
  steps: Steps; // what the ask box said: Fewer steps or More steps (G8)
};

/** A check written by rule from Explore (api/checks/rules.py), and what a try of it found. */
export type CheckRule =
  | { kind: "filled" | "unique"; column: string }
  | { kind: "between"; column: string; low: string; high: string }
  | { kind: "one_of"; column: string; values: string[] }
  | { kind: "visual"; form: VisualForm; op: "least" | "most" | "exactly"; value: string }
  | { kind: "no_match"; filter: LensFilter };
export type CheckTry = { title: string; sql: string; passed: boolean; rows: number };
export type CheckOffer = { rule: CheckRule; title: string; passed: boolean; rows: number };

/** Fewer steps, or More steps: one idea per step. */
export type Steps = "fewest" | "clear";

export type Busy = { ask_id: number; text: string; status: string };

export type NoteState = {
  note: NoteView | null;
  draft: NoteView | null; // a change that has run and waits for Accept or Reject
  title: string | null; // the note's name: the builder's, else the agent's, at any stage (G3)
  version: number | null;
  can_undo: boolean;
  stale: string[] | null; // ids of the tables replaced since the run on the page
  busy: Busy | null;
  chat: ChatItem[];
};

/** One note of the workspace, as GET /api/notes lists it. */
export type NoteItem = { id: string; title: string };

// Phase 4: the lens on a table under the page (api/tables/lens.py), Left out and follow (api/follow/).
export type LensOp = "is" | "not" | "has" | "gt" | "lt" | "blank";
export type LensRule = { column: string; op: LensOp; value: string };
export type LensFilter = { any: boolean; rules: LensRule[] };
export type LensSort = { column: string; dir: "asc" | "desc" };
/** hide is the page's own: the rows calls always send every column. */
export type Lens = { hide: string[]; sort: LensSort[]; filter: LensFilter };

export type LeftOut = {
  from: string; // the card of the table read
  on: string[]; // the columns compared, as the table names them. Empty: cannot be matched
  total: number | null;
  columns: string[];
  rows: (string | null)[][];
};

export type FollowedAt =
  | { matched: string[]; rules: LensRule[]; total: number; columns: { name: string; type: string }[]; rows: (string | null)[][]; stop?: undefined }
  | { matched: []; rules: []; stop: string | null };
export type FollowAsk = { from: string; row?: Record<string, string | null>; filter?: LensFilter; all?: boolean }; // all: a check, every row that breaks it
