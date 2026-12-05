// The one file that knows a URL. Every call the page makes to the server is a function here.
import type { Attached, CodeBlock, NoteState, RowsView, Table, UploadResult } from "./types";

const NOTE = "n1"; // one workspace, one note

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
  ask: (text: string, attached: Attached[]) =>
    call<{ ask_id: number }>(`/api/notes/${NOTE}/asks`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, attached, plan_first: false }),
    }),
  /** POST /api/notes/{id}/draft/accept: the draft becomes current. It has run, so nothing runs. */
  acceptDraft: () => call<{ version: number }>(`/api/notes/${NOTE}/draft/accept`, { method: "POST" }),
  /** POST /api/notes/{id}/draft/reject: the draft and its tables are dropped. */
  rejectDraft: () => call<{ version: number }>(`/api/notes/${NOTE}/draft/reject`, { method: "POST" }),
};
