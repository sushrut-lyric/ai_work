// The one file that knows a URL. Every call the page makes to the server is a function here.
import type { Attached, CheckOffer, CheckRule, CheckTry, CodeBlock, Current, ColumnProfile, FollowAsk, FollowedAt, LeftOut, Lens, NoteItem, NoteState, Ran, RowsView, Steps, Table, UploadResult, VersionItem, Visual, VisualForm } from "./types";

const OPEN_KEY = "poc-note"; // the note this browser opened last
const FIRST_NOTE = "n1";
let NOTE = readOpen();

function readOpen(): string {
  try {
    return window.localStorage.getItem(OPEN_KEY) ?? FIRST_NOTE;
  } catch {
    return FIRST_NOTE;
  }
}

/** The note every call below is about. Remembered in this browser. */
export const openNote = {
  current: () => NOTE,
  to(id: string): void {
    NOTE = id;
    try {
      window.localStorage.setItem(OPEN_KEY, id);
    } catch {
      // a browser that keeps nothing opens the first note next time
    }
  },
};

const JSON_HEADERS = { "Content-Type": "application/json" };

/** A lens as the rows calls read it: sort=cost_usd:desc&filter=[...]&any=false. Hidden columns stay on the page. */
function lensQuery(lens?: Lens | null, cols?: string[]): string {
  const q = new URLSearchParams();
  if (lens?.sort.length) q.set("sort", lens.sort.map((s) => `${s.column}:${s.dir}`).join(","));
  if (lens?.filter.rules.length) {
    q.set("filter", JSON.stringify(lens.filter.rules));
    q.set("any", String(lens.filter.any));
  }
  if (cols?.length) q.set("cols", cols.join(","));
  const text = q.toString();
  return text ? "&" + text : "";
}

export class SignedOut extends Error {}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { credentials: "same-origin", ...init });
  if (response.status === 401) throw new SignedOut();
  const text = await response.text();
  let body: unknown = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    throw new Error(`The server sent an answer the page cannot read (status ${response.status}).`);
  }
  if (!response.ok) {
    const message = (body as { error?: { message?: string } } | null)?.error?.message;
    throw new Error(message ?? `The server refused the request (status ${response.status}).`);
  }
  return body as T;
}

export const api = {
  /** POST /api/login. Resolves to the reason when the passphrase is refused. */
  async login(passphrase: string): Promise<string | null> {
    const response = await fetch("/api/login", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ passphrase }),
    });
    if (response.ok) return null;
    const body = (await response.json()) as { error?: { message?: string } };
    return body.error?.message ?? "The passphrase was refused.";
  },
  /** GET /api/notes/{id}/tables: the open note's tables. Each note has its own. */
  listTables: () => call<Table[]>(`/api/notes/${NOTE}/tables`),
  /** POST /api/notes/{id}/tables: one result for each file, in the order sent. */
  uploadTables(files: File[]): Promise<UploadResult[]> {
    const form = new FormData();
    files.forEach((file) => form.append("files", file));
    return call<UploadResult[]>(`/api/notes/${NOTE}/tables`, { method: "POST", body: form });
  },
  /** DELETE /api/notes/{id}/tables/{table}: hidden at once, so Undo can bring it back. */
  deleteTable: (id: string) => call<{ ok: boolean }>(`/api/notes/${NOTE}/tables/${id}`, { method: "DELETE" }),
  /** POST /api/notes/{id}/tables/{table}/restore: Undo of a delete. */
  restoreTable: (id: string) => call<{ ok: boolean }>(`/api/notes/${NOTE}/tables/${id}/restore`, { method: "POST" }),
  /** GET /api/notes/{id}/tables/{table}/rows, through the lens when there is one. */
  rows: (id: string, lens?: Lens | null) => call<RowsView>(`/api/notes/${NOTE}/tables/${id}/rows?limit=100${lensQuery(lens)}`),
  /** GET /api/notes/{id}/rows/{element}: the first rows of a step, or of the step an output is. */
  elementRows: (id: string, lens?: Lens | null) => call<RowsView>(`/api/notes/${NOTE}/rows/${id}?limit=100${lensQuery(lens)}`),
  /** GET /api/notes/{id}/tables/{table}/rows.csv or /api/notes/{id}/rows/{element}.csv: every row that passes, as a file.
   * Resolves to whether the file stopped at the server's cap. */
  async download(id: string, input: boolean, lens: Lens, cols: string[], name: string): Promise<boolean> {
    const path = input ? `/api/notes/${NOTE}/tables/${id}/rows.csv` : `/api/notes/${NOTE}/rows/${id}.csv`;
    const response = await fetch(`${path}?${lensQuery(lens, cols).slice(1)}`, { credentials: "same-origin" });
    if (response.status === 401) throw new SignedOut();
    if (!response.ok) throw new Error(`The rows could not be downloaded (status ${response.status}).`);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(await response.blob());
    link.download = name.replace(/[^\w .-]+/g, "_") + ".csv";
    link.click();
    URL.revokeObjectURL(link.href);
    return response.headers.get("X-Rows-Cut") === "true";
  },
  /** GET /api/notes/{id}/left-out/{step}: for each table the step reads, its rows with no row in the step. */
  leftOut: (step: string) => call<LeftOut[]>(`/api/notes/${NOTE}/left-out/${step}`),
  /** POST /api/notes/{id}/follow: a row or a filter followed back, for every table upstream. */
  follow: (ask: FollowAsk) => call<{ at: Record<string, FollowedAt> }>(`/api/notes/${NOTE}/follow`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(ask) }),
  /** POST /api/notes/{id}/follow with a table: that one table, with the builder's lens on top. */
  followOne: (ask: FollowAsk, table: string, lens: Lens) =>
    call<FollowedAt>(`/api/notes/${NOTE}/follow`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify({ ...ask, table, lens: { sort: lens.sort, filter: lens.filter } }) }),
  /** GET /api/notes/{id}/code: one query for each output. */
  code: () => call<CodeBlock[]>(`/api/notes/${NOTE}/code`),
  /** POST /api/notes/{id}/undo: the previous version becomes current. */
  undo: () => call<{ version: number }>(`/api/notes/${NOTE}/undo`, { method: "POST" }),
  /** GET /api/notes/{id}: the whole state of the note, and what the agent is doing. */
  getNote: () => call<NoteState>(`/api/notes/${NOTE}`),
  /** POST /api/notes/{id}/asks: starts an ask and answers at once. */
  ask: (text: string, attached: Attached[], planFirst = false, steps: Steps = "clear") =>
    call<{ ask_id: number }>(`/api/notes/${NOTE}/asks`, {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ text, attached, plan_first: planFirst, steps }),
    }),
  /** POST /api/notes/{id}/draft/accept: the draft becomes current. It has run, so nothing runs. */
  acceptDraft: () => call<{ version: number }>(`/api/notes/${NOTE}/draft/accept`, { method: "POST" }),
  /** POST /api/notes/{id}/draft/reject: the draft and its tables are dropped. */
  rejectDraft: () => call<{ version: number }>(`/api/notes/${NOTE}/draft/reject`, { method: "POST" }),
  /** POST /api/notes/{id}/plan/build: the plan runs and becomes current. */
  buildPlan: () => call<{ version: number }>(`/api/notes/${NOTE}/plan/build`, { method: "POST" }),
  /** POST /api/notes/{id}/plan/discard: the plan is dropped. Nothing had run. */
  discardPlan: () => call<{ ok: boolean }>(`/api/notes/${NOTE}/plan/discard`, { method: "POST" }),
  /** PATCH /api/notes/{id}/names: a title or a group name. Nothing runs. Answers with the name it replaced. */
  rename: (id: string, name: string) =>
    call<{ was: string }>(`/api/notes/${NOTE}/names`, { method: "PATCH", headers: JSON_HEADERS, body: JSON.stringify({ id, name }) }),
  /** DELETE /api/notes/{id}/checks/{check}: a new version without the check, current at once. Nothing runs. */
  removeCheck: (check: string) => call<{ version: number }>(`/api/notes/${NOTE}/checks/${check}`, { method: "DELETE" }),
  /** GET /api/notes/{id}/versions: every built or accepted version, newest first. */
  versions: () => call<VersionItem[]>(`/api/notes/${NOTE}/versions`),
  /** POST /api/notes/{id}/versions/{n}/current: version n is current again, run first if its tables are gone. */
  makeCurrent: (n: number) => call<Current>(`/api/notes/${NOTE}/versions/${n}/current`, { method: "POST" }),
  /** POST /api/notes/{id}/run: the current version on the tables as they are now. Answers when done. */
  run: () => call<Ran>(`/api/notes/${NOTE}/run`, { method: "POST" }),
  /** GET /api/notes/{id}/compare/{output}?side=before|after: the rows only one side has. */
  compareRows: (output: string, side: "before" | "after") =>
    call<RowsView>(`/api/notes/${NOTE}/compare/${output}?side=${side}&limit=100`),
  /** GET /api/notes/{id}/profile/{element}: each column of an input, or of a step's table. */
  profile: (id: string) => call<ColumnProfile[]>(`/api/notes/${NOTE}/profile/${id}`),
  /** GET /api/notes/{id}/visuals: every visual of the note, each with its rows. */
  visuals: () => call<Visual[]>(`/api/notes/${NOTE}/visuals`),
  /** PUT /api/notes/{id}/visuals: one form. No version, no draft, no run. Answers with all of them. */
  putVisual: (form: VisualForm) =>
    call<{ id: string; visuals: Visual[] }>(`/api/notes/${NOTE}/visuals`, { method: "PUT", headers: JSON_HEADERS, body: JSON.stringify(form) }),
  /** DELETE /api/notes/{id}/visuals/{visual}: answers with the form removed, so Undo can put it back. */
  /** PATCH /api/notes/{id}/visuals/{visual} {title}: its name. Nothing runs. Answers with the name it had. */
  renameVisual: (id: string, title: string) =>
    call<{ was: string; visuals: Visual[] }>(`/api/notes/${NOTE}/visuals/${id}`, { method: "PATCH", headers: JSON_HEADERS, body: JSON.stringify({ title }) }),
  /** POST /api/notes/{id}/visuals/preview: the form drawn while it is picked. Nothing is kept. */
  previewVisual: (form: VisualForm) =>
    call<Visual>(`/api/notes/${NOTE}/visuals/preview`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(form) }),
  /** GET /api/notes/{id}/checks/suggest: the checks that fit a column, each tried. */
  suggestChecks: (on: string, column: string) =>
    call<CheckOffer[]>(`/api/notes/${NOTE}/checks/suggest?on=${encodeURIComponent(on)}&column=${encodeURIComponent(column)}`),
  /** POST /api/notes/{id}/checks/try: passes now, or fails on N rows. Nothing is kept. */
  tryCheck: (on: string, rule: CheckRule) =>
    call<CheckTry>(`/api/notes/${NOTE}/checks/try`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify({ on, rule }) }),
  /** POST /api/notes/{id}/checks: a new version with the check, at once. Nothing runs again. */
  addCheck: (on: string, rule: CheckRule, title: string) =>
    call<{ version: number; id: string }>(`/api/notes/${NOTE}/checks`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify({ on, rule, title }) }),
  deleteVisual: (id: string) =>
    call<{ removed: VisualForm & { id: string }; visuals: Visual[] }>(`/api/notes/${NOTE}/visuals/${id}`, { method: "DELETE" }),
  /** GET /api/notes: the notes of the workspace. */
  listNotes: () => call<NoteItem[]>("/api/notes"),
  /** POST /api/notes: a new empty note. */
  newNote: () => call<NoteItem>("/api/notes", { method: "POST" }),
  /** DELETE /api/notes/{id}/content: Clear this note. Everything in it goes; its name stays. */
  clearNote: () => call<{ ok: boolean }>(`/api/notes/${NOTE}/content`, { method: "DELETE" }),
  /** DELETE /api/notes/{id}: the note, its versions, runs, chat and tables. Refused for the only note. */
  deleteNote: (id: string) => call<{ ok: boolean }>(`/api/notes/${id}`, { method: "DELETE" }),
};
