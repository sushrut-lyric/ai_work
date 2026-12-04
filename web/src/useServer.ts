// All server state in one hook. Every read replaces the state whole; nothing is patched in place.
import { useCallback, useEffect, useState } from "react";

import { SignedOut, api } from "./api";
import type { Rejection, Table } from "./types";

export type Uploaded = { ok: number; bad: number };

export function useServer() {
  const [tables, setTables] = useState<Table[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [rejected, setRejected] = useState<Rejection[]>([]);
  const [signedOut, setSignedOut] = useState(false);
  const [error, setError] = useState<string | null>(null);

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

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const upload = useCallback(
    async (files: File[]): Promise<Uploaded | undefined> => {
      setLoading(true);
      const results = await guard(() => api.uploadTables(files));
      if (results) {
        setRejected(
          results.flatMap((r) => (r.ok ? [] : [{ file: r.file ?? "", reason: r.reason ?? "" }])),
        );
        await refresh();
      }
      setLoading(false);
      if (!results) return undefined;
      const ok = results.filter((r) => r.ok).length;
      return { ok, bad: results.length - ok };
    },
    [guard, refresh],
  );

  const remove = useCallback(
    async (id: string): Promise<boolean> => {
      const done = await guard(() => api.deleteTable(id));
      if (done) await refresh();
      return Boolean(done);
    },
    [guard, refresh],
  );

  return {
    tables,
    loaded,
    loading,
    rejected,
    signedOut,
    error,
    clearError: () => setError(null),
    refresh,
    upload,
    remove,
  };
}
