// The one file that knows a URL. Every call the page makes to the server is a function here.
import type { Attached, CodeBlock, ColumnProfile, NoteItem, NoteState, Ran, RowsView, Table, UploadResult, Visual, VisualForm } from "./types";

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
  /** GET /api/tables */
  listTables: () => call<Table[]>("/api/tables"),
  /** POST /api/tables: one result for each file, in the order sent. */
  uploadTables(files: File[]): Promise<UploadResult[]> {
    const form = new FormData();
    files.forEach((file) => form.append("files", file));
    return call<UploadResult[]>("/api/tables", { method: "POST", body: form });
  },
  /** DELETE /api/tables/{id} */
  deleteTable: (id: string) => call<{ ok: boolean }>(`/api/tables/${id}`, { method: "DELETE" }),
  /** GET /api/tables/{id}/rows */
  rows: (id: string) => call<RowsView>(`/api/tables/${id}/rows?limit=100`),
  /** GET /api/notes/{id}/rows/{element}: the first rows of a step, or of the step an output is. */
  elementRows: (id: string) => call<RowsView>(`/api/notes/${NOTE}/rows/${id}?limit=100`),
  /** GET /api/notes/{id}/code: one query for each output. */
  code: () => call<CodeBlock[]>(`/api/notes/${NOTE}/code`),
  /** POST /api/notes/{id}/undo: the previous version becomes current. */
  undo: () => call<{ version: number }>(`/api/notes/${NOTE}/undo`, { method: "POST" }),
  /** GET /api/notes/{id}: the whole state of the note, and what the agent is doing. */
  getNote: () => call<NoteState>(`/api/notes/${NOTE}`),
  /** POST /api/notes/{id}/asks: starts an ask and answers at once. */
  ask: (text: string, attached: Attached[], planFirst = false) =>
    call<{ ask_id: number }>(`/api/notes/${NOTE}/asks`, {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ text, attached, plan_first: planFirst }),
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
  deleteVisual: (id: string) =>
    call<{ removed: VisualForm & { id: string }; visuals: Visual[] }>(`/api/notes/${NOTE}/visuals/${id}`, { method: "DELETE" }),
  /** GET /api/notes: the notes of the workspace. */
  listNotes: () => call<NoteItem[]>("/api/notes"),
  /** POST /api/notes: a new empty note. */
  newNote: () => call<NoteItem>("/api/notes", { method: "POST" }),
  /** DELETE /api/notes/{id}: the note, its versions, runs and chat. Refused for the only note. */
  deleteNote: (id: string) => call<{ ok: boolean }>(`/api/notes/${id}`, { method: "DELETE" }),
};
