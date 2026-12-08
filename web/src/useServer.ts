// All server state in one hook. Every read replaces the state whole; nothing is patched in place.
import { useCallback, useEffect, useState } from "react";

import { SignedOut, api, openNote } from "./api";
import type { Attached, CheckRule, NoteItem, NoteState, Rejection, Steps, Table } from "./types";

const POLL_MS = 1000; // while the agent works, the state is read this often

type Uploaded = { ok: number; bad: number; replaced: string | null }; // the name of a table replaced

export function useServer() {
  const [tables, setTables] = useState<Table[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [rejected, setRejected] = useState<Rejection[]>([]);
  const [signedOut, setSignedOut] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [state, setState] = useState<NoteState | null>(null);
  const [notes, setNotes] = useState<NoteItem[]>([]);

  const guard = useCallback(async <T,>(work: () => Promise<T>): Promise<T | undefined> => {
    try {
      return await work();
    } catch (failure) {
      if (failure instanceof SignedOut) setSignedOut(true);
      else setError(failure instanceof Error ? failure.message : String(failure));
      return undefined;
    }
  }, []);

  const refresh = useCallback(async () => {
    const found = await guard(api.listTables);
    if (found) setTables(found);
  }, [guard]);

  const refreshNote = useCallback(async () => {
    const found = await guard(api.getNote);
    if (found) setState(found);
  }, [guard]);

  const refreshNotes = useCallback(async () => {
    const found = await guard(api.listNotes);
    if (found) setNotes(found);
    return found;
  }, [guard]);

  /** The note this browser opened last, or the first one if that note was deleted elsewhere. */
  const firstNote = useCallback(async () => {
    const found = await refreshNotes();
    if (found?.length && !found.some((n) => n.id === openNote.current())) openNote.to(found[0].id);
    await refreshNote();
  }, [refreshNotes, refreshNote]);

  // Until both first reads answer the page says it is loading: an empty note would look like lost work.
  useEffect(() => {
    void Promise.all([refresh(), firstNote()]).then(() => setLoaded(true));
  }, [refresh, firstNote]);

  // One read at a time: the next one is asked for POLL_MS after the last answered, never on top of it.
  const working = state?.busy != null;
  useEffect(() => {
    if (!working) return;
    let alive = true;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      await refreshNote();
      if (alive) timer = setTimeout(() => void tick(), POLL_MS);
    };
    timer = setTimeout(() => void tick(), POLL_MS);
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [working, refreshNote]);

  const upload = useCallback(
    async (files: File[]): Promise<Uploaded | undefined> => {
      setLoading(true);
      const results = await guard(() => api.uploadTables(files));
      if (results) {
        setRejected(
          results.flatMap((r) => (r.ok ? [] : [{ file: r.file ?? "", reason: r.reason ?? "" }])),
        );
        await Promise.all([refresh(), refreshNote()]);
      }
      setLoading(false);
      if (!results) return undefined;
      const ok = results.filter((r) => r.ok).length;
      const replaced = results.find((r) => r.ok && r.replaced)?.table?.name ?? null;
      return { ok, bad: results.length - ok, replaced };
    },
    [guard, refresh, refreshNote],
  );

  const remove = useCallback(
    async (id: string): Promise<boolean> => {
      const done = await guard(() => api.deleteTable(id));
      if (done) await Promise.all([refresh(), refreshNote()]);
      return Boolean(done);
    },
    [guard, refresh, refreshNote],
  );

  const ask = useCallback(
    async (text: string, attached: Attached[] = [], planFirst = false, steps: Steps = "clear"): Promise<boolean> => {
      const started = await guard(() => api.ask(text, attached, planFirst, steps));
      await refreshNote();
      return Boolean(started);
    },
    [guard, refreshNote],
  );

  const undo = useCallback(async (): Promise<number | undefined> => {
    const done = await guard(api.undo);
    await refreshNote();
    return done?.version;
  }, [guard, refreshNote]);

  const decide = useCallback(
    async (accept: boolean): Promise<number | undefined> => {
      const done = await guard(accept ? api.acceptDraft : api.rejectDraft);
      await refreshNote();
      return done?.version;
    },
    [guard, refreshNote],
  );

  /** A call that changes the note, then one read of it. Resolves to the answer, or undefined. */
  const change = useCallback(
    async <T,>(work: () => Promise<T>): Promise<T | undefined> => {
      const done = await guard(work);
      await refreshNote();
      return done;
    },
    [guard, refreshNote],
  );

  const switchTo = useCallback(
    async (id: string) => {
      openNote.to(id);
      setLoaded(false);
      setState(null);
      await Promise.all([refreshNote(), refreshNotes(), refresh()]); // each note has its own tables
      setLoaded(true);
    },
    [refresh, refreshNote, refreshNotes],
  );

  const newNote = useCallback(async () => {
    const made = await guard(api.newNote);
    if (made) await switchTo(made.id);
  }, [guard, switchTo]);

  const deleteNote = useCallback(async (): Promise<boolean> => {
    const done = await guard(() => api.deleteNote(openNote.current()));
    if (!done) return false;
    const left = await refreshNotes();
    if (left?.length) await switchTo(left[0].id);
    return true;
  }, [guard, refreshNotes, switchTo]);

  return {
    tables,
    notes,
    refreshNotes,
    newNote,
    openNote: switchTo,
    deleteNote,
    rename: (id: string, name: string) => change(() => api.rename(id, name)),
    addCheck: (on: string, rule: CheckRule, title: string) => change(() => api.addCheck(on, rule, title)),
    restoreTable: async (id: string) => {
      const done = await guard(() => api.restoreTable(id));
      await Promise.all([refresh(), refreshNote()]);
      return Boolean(done);
    },
    clearNote: async () => {
      const done = await guard(api.clearNote);
      await Promise.all([refresh(), refreshNote(), refreshNotes()]);
      return Boolean(done);
    },
    removeCheck: (id: string) => change(() => api.removeCheck(id)),
    buildPlan: async () => {
      const timer = setInterval(() => void refreshNote(), POLL_MS); // the steps show as they run
      try {
        return await change(api.buildPlan);
      } finally {
        clearInterval(timer);
      }
    },
    discardPlan: () => change(api.discardPlan),
    makeCurrent: async (n: number) => {
      const timer = setInterval(() => void refreshNote(), POLL_MS); // an old version runs first
      try {
        return await change(() => api.makeCurrent(n));
      } finally {
        clearInterval(timer);
      }
    },
    run: async () => {
      const timer = setInterval(() => void refreshNote(), POLL_MS); // the steps show as they run
      try {
        return await change(api.run);
      } finally {
        clearInterval(timer);
      }
    },
    loaded,
    loading,
    rejected,
    signedOut,
    error,
    clearError: () => setError(null),
    state,
    refresh,
    upload,
    remove,
    ask,
    undo,
    accept: () => decide(true),
    reject: () => decide(false),
  };
}
