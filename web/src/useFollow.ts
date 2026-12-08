// What the builder is looking into: the lens on each table, the row picked, and what is followed back.
// Plain state, never saved: a change to the note, another note or a reload clears it all.
import { useEffect, useState } from "react";

import { api } from "./api";
import { plural } from "./base/format";
import { filterWord } from "./details/lens";
import type { FollowLook } from "./page/look";
import type { FollowAsk, FollowedAt, Lens, LensFilter, NoteView } from "./types";

export type Pick = { on: string; i: number; row: Record<string, string | null> };

/** A row or a filter followed back: the card it started on and, by card, what the server found upstream. */
export type Followed = {
  shown: string; // the card the builder followed from: a step, an output or a check
  ask: FollowAsk;
  filter: LensFilter | null; // null for one row, and for every row of a check
  n: number; // rows followed
  at: Record<string, FollowedAt>;
};

export function useFollow(stamp: string, say: (text: string) => void) {
  const [lenses, setLenses] = useState<Record<string, Lens>>({});
  const [pick, setPick] = useState<Pick | null>(null);
  const [follow, setFollow] = useState<Followed | null>(null);
  useEffect(() => {
    setLenses({});
    setPick(null);
    setFollow(null);
  }, [stamp]);

  const setLens = (id: string, lens: Lens) => {
    setLenses((all) => ({ ...all, [id]: lens }));
    setPick(null); // the picked row may not pass the new lens
  };
  const start = async (shown: string, ask: FollowAsk, filter: LensFilter | null, n: number) => {
    try {
      const found = await api.follow(ask);
      setFollow({ shown, ask, filter, n, at: found.at });
    } catch (failure) {
      say((failure as Error).message);
    }
  };
  const clear = () => {
    setFollow(null);
    setPick(null);
    setLenses({});
  };
  return {
    lens: (id: string): Lens | undefined => lenses[id],
    setLens,
    pick,
    setPick,
    follow,
    followRow: (id: string, p: Pick) => start(id, { from: id, row: p.row }, null, 1),
    followFilter: (id: string, filter: LensFilter, n: number) => start(id, { from: id, filter }, filter, n),
    followAll: (id: string, n: number) => start(id, { from: id, all: true }, null, n),
    clear,
    filtersOn: Object.values(lenses).some((l) => l.filter.rules.length > 0),
  };
}

export type FollowState = ReturnType<typeof useFollow>;

/** What the cards need of a follow: start is the step behind the card it started on. */
export function followLook(follow: Followed | null, note: NoteView | null): FollowLook | null {
  if (!follow) return null;
  const start = note?.outputs.find((o) => o.id === follow.shown)?.step ?? follow.shown;
  const check = note?.checks.some((c) => c.id === follow.shown) ?? false;
  return { shown: follow.shown, start, filter: follow.filter !== null || !!follow.ask.all, check, at: follow.at };
}

/** G7: what the Filter panel shows locked above the rules when what is followed cannot be written
as rules on this table: every row of a check, or a filter on columns this table does not carry. */
export function lockLine(follow: Followed | null, rules: number, from: string): string | null {
  if (!follow) return null;
  if (follow.ask.all) return `Rows behind the ${plural(follow.n, "row")} that break "${from}"`;
  if (follow.filter && rules < follow.filter.rules.length) return `Rows behind ${from} where ${filterWord(follow.filter)}`;
  return null;
}
