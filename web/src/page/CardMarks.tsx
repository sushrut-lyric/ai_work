// What a card shows on its right in phase 2: @ to point the agent at it, its menu, and its mark in a draft.
import { At, Mark } from "../base/marks";
import { More } from "../base/More";
import type { Mark as MarkKind } from "../types";
import { shownMark, type Look } from "./look";

export function CardMarks({ look, id, mark, ready }: { look: Look; id: string; mark: MarkKind | null; ready: boolean }) {
  const at = look.at;
  const edit = look.edit;
  const items = edit && ready ? edit.menuFor(id) : [];
  const shown = shownMark(look, id, mark);
  return (
    <>
      {at && ready && <At item={at.refOf(id)} on={at.keys.includes(id)} onToggle={at.toggle} />}
      {edit && items.length > 0 && <More id={"c:" + id} items={items} open={edit.menu === "c:" + id} onOpen={edit.setMenu} hover />}
      {shown && <Mark kind={shown} />}
      {shown && !look.draft && <span className="k-meta px-new">new</span>}
    </>
  );
}

/** " · was N" when a draft or a Run on new data moved the rows: the server sends was only then. */
export function wasRows(was: { rows: number | null } | null, rows: number | null, fmt: (n: number) => string): string {
  return was && was.rows !== null && was.rows !== rows ? ` · was ${fmt(was.rows)}` : "";
}
