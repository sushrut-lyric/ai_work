// What the table under the page shows for one card and one tab, read from the server: its rows through
// the lens, what is followed into it, its Left out, or the rows only one side has.
import { useEffect, useState } from "react";

import { api } from "../api";
import type { El } from "../page/elements";
import type { FollowedAt, LeftOut, Lens, LensRule, RowsView } from "../types";
import type { Tab } from "../useView";
import type { Followed } from "../useFollow";
import { lensAsks } from "./lens";

export type Shown =
  | { kind: "rows"; rows: RowsView; matched: string[] | null; locked: LensRule[] }
  | { kind: "stop"; step: string | null }
  | { kind: "left"; found: LeftOut[] }
  | { kind: "failed" };

/** The step behind a card: an output is the table of its step. */
export const tableOf = (el: El): string => (el.kind === "output" ? el.x.step : el.id);

/** What is followed into this card, when it is upstream of what the builder follows. */
export function followedInto(el: El, follow: Followed | null): FollowedAt | null {
  if (!follow || el.kind === "check" || el.id === follow.shown) return null;
  return follow.at[tableOf(el)] ?? null;
}

function fromFollow(at: FollowedAt): Shown {
  if (at.stop !== undefined) return { kind: "stop", step: at.stop };
  return { kind: "rows", rows: { total: at.total, columns: at.columns, rows: at.rows }, matched: at.matched, locked: at.rules };
}

function read(el: El, tab: Tab, lens: Lens | undefined, follow: Followed | null): Promise<Shown> {
  const rows = (got: Promise<RowsView>) => got.then((r): Shown => ({ kind: "rows", rows: r, matched: null, locked: [] }));
  if (tab === "left") return api.leftOut(el.id).then((found): Shown => ({ kind: "left", found }));
  if (tab === "before" || tab === "after") return rows(api.compareRows(el.id, tab));
  if (el.kind === "check") return rows(api.elementRows(el.id));
  const into = followedInto(el, follow);
  if (into && follow) {
    if (into.stop !== undefined || !lensAsks(lens)) return Promise.resolve(fromFollow(into));
    return api.followOne(follow.ask, tableOf(el), lens!).then(fromFollow);
  }
  const asked = lensAsks(lens) ? lens : null;
  return rows(el.kind === "input" ? api.rows(el.id, asked) : api.elementRows(el.id, asked));
}

/** `key` names one card, one tab, one note state, one lens and one follow: rows of another are never drawn. */
export function useRows(el: El, tab: Tab, stamp: string, can: boolean, lens: Lens | undefined, follow: Followed | null) {
  const asked = lensAsks(lens) ? JSON.stringify({ s: lens!.sort, f: lens!.filter }) : "";
  const into = followedInto(el, follow) ? JSON.stringify(follow!.ask) : "";
  const key = `${el.id}:${stamp}:${tab}:${asked}:${into}`;
  const [got, setGot] = useState<{ key: string; shown: Shown } | null>(null);
  useEffect(() => {
    if (!can || tab === "explore") return;
    let current = true;
    read(el, tab, lens, follow).then(
      (shown) => current && setGot({ key, shown }),
      () => current && setGot({ key, shown: { kind: "failed" } }),
    );
    return () => {
      current = false;
    };
  }, [key, can]); // the key holds everything the read depends on
  return got && got.key === key ? got.shown : null;
}
