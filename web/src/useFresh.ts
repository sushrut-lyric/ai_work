// The marks of a draft kept on the cards after Accept (G9), until the next ask, Undo or Clear marks.
import { useState } from "react";

import type { Counts, Mark, NoteView } from "./types";

export type Fresh = { version: number; marks: Record<string, Mark>; counts: Pick<Counts, Mark> };

/** The marks the server put on the draft's cards. A deleted card is gone after Accept, so it has none. */
function marksOf(draft: NoteView): Record<string, Mark> {
  const cards = [...draft.steps, ...draft.outputs, ...draft.checks];
  return Object.fromEntries(cards.flatMap((c) => (c.mark && c.mark !== "deleted" ? [[c.id, c.mark]] : [])));
}

export function useFresh() {
  const [fresh, setFresh] = useState<Fresh | null>(null);
  return {
    fresh,
    keep: (draft: NoteView, version: number) => {
      const c = draft.counts;
      setFresh({ version, marks: marksOf(draft), counts: { added: c?.added ?? 0, modified: c?.modified ?? 0, deleted: c?.deleted ?? 0 } });
    },
    /** One card the builder added at once, such as a check from Explore (G12). */
    mark: (version: number, id: string) => setFresh({ version, marks: { [id]: "added" }, counts: { added: 1, modified: 0, deleted: 0 } }),
    clear: () => setFresh(null),
  };
}
