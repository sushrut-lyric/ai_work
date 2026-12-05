// All server state in one hook. Every read replaces the state whole; nothing is patched in place.
import { useCallback, useEffect, useState } from "react";

import { SignedOut, api } from "./api";
import type { Attached, NoteState, Rejection, Table } from "./types";

const POLL_MS = 1000; // while the agent works, the state is read this often

type Uploaded = { ok: number; bad: number };

export function useServer() {
  const [tables, setTables] = useState<Table[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [rejected, setRejected] = useState<Rejection[]>([]);
  const [signedOut, setSignedOut] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [state, setState] = useState<NoteState | null>(null);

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
    setLoaded(true);
  }, [guard]);

  const refreshNote = useCallback(async () => {
    const found = await guard(api.getNote);
    if (found) setState(found);
  }, [guard]);

  useEffect(() => {
    void refresh();
    void refreshNote();
  }, [refresh, refreshNote]);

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
      return { ok, bad: results.length - ok };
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
    async (text: string, attached: Attached[] = []): Promise<boolean> => {
      const started = await guard(() => api.ask(text, attached));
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

  return {
    tables,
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
