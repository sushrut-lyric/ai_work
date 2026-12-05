// What a card shows on its right in phase 2: @ to point the agent at it, and its mark in a draft.
import { At, Mark } from "../base/marks";
import type { Mark as MarkKind } from "../types";
import type { Look } from "./look";

export function CardMarks({ look, id, mark, ready }: { look: Look; id: string; mark: MarkKind | null; ready: boolean }) {
  const at = look.at;
  return (
    <>
      {at && ready && <At item={at.refOf(id)} on={at.keys.includes(id)} onToggle={at.toggle} />}
      {look.draft && mark && <Mark kind={mark} />}
    </>
  );
}

/** " · was N" when a draft moved the rows. */
export function wasRows(look: Look, was: { rows: number | null } | null, rows: number | null, fmt: (n: number) => string): string {
  return look.draft && was && was.rows !== null && was.rows !== rows ? ` · was ${fmt(was.rows)}` : "";
}
