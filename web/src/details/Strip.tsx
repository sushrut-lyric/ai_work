// In a draft: what the draft did to this card, and arrows to step through every changed card.
import { I } from "../base/icons";
import { Mark } from "../base/marks";
import type { El } from "../page/elements";
import type { Mark as MarkKind, NoteView } from "../types";

const MARK_WORD: Record<MarkKind, string> = { added: "Added", modified: "Modified", deleted: "Deleted" };

export function Strip({ el, note, onOpen }: { el: El; note: NoteView; onOpen: (id: string) => void }) {
  if (el.kind === "input") return null;
  const mark = el.x.mark;
  if (!mark) {
    if (el.kind === "step" && el.x.was) {
      return (
        <div className="px-strip quiet">
          <span className="k-meta">Not changed itself. It ran again because a step upstream changed.</span>
        </div>
      );
    }
    return null;
  }
  const pend = [...note.steps, ...note.outputs, ...note.checks].filter((c) => c.mark);
  const at = pend.findIndex((c) => c.id === el.id);
  const go = (by: number) => onOpen(pend[(at + by + pend.length) % pend.length].id);
  return (
    <div id="strip" className="px-strip">
      <Mark kind={mark} />
      <b>{MARK_WORD[mark]} in this draft</b>
      <span className="k-meta num" style={{ marginLeft: "auto" }}>
        {at + 1} of {pend.length}
      </span>
      <button id="strip-prev" className="iconbtn sm" disabled={pend.length < 2} onClick={() => go(-1)}>
        <I n="chevUp" s={11} />
      </button>
      <button id="strip-next" className="iconbtn sm" disabled={pend.length < 2} onClick={() => go(1)}>
        <I n="chevDown" s={11} />
      </button>
    </div>
  );
}
