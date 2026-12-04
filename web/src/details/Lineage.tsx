// Lineage: what a card reads, and what reads it. Each name is a link that opens that card.
import type { ReactNode } from "react";

import type { NoteView } from "../types";
import { Acc } from "./Acc";
import { find, label, type Names } from "../page/elements";

type Props = {
  note: NoteView;
  id: string;
  input: boolean;
  names: Names;
  section: { open: boolean; onToggle: () => void };
  onOpen: (id: string) => void;
  onPeek: (id: string | null) => void;
};

export function Lineage({ note, id, input, names, section, onOpen, onPeek }: Props) {
  const up = note.edges.filter((e) => e.to === id).map((e) => e.from);
  const down = note.edges.filter((e) => e.from === id).map((e) => e.to);
  const link = (to: string): ReactNode => {
    const el = find(note, to);
    return (
      <button key={to} className="k-link" onClick={() => onOpen(to)} onMouseEnter={() => onPeek(to)} onMouseLeave={() => onPeek(null)}>
        {el ? label(el, names) : to}
      </button>
    );
  };
  const sum = input ? `${down.length} downstream` : `${up.length} upstream · ${down.length} downstream`;
  return (
    <Acc id="sec-flow" name="Lineage" sum={sum} {...section}>
      {!input && (
        <div className="dl">
          <span className="dt">Upstream</span>
          <span className="dd">{up.length ? up.map(link) : <span className="k-meta">Nothing</span>}</span>
        </div>
      )}
      <div className="dl">
        <span className="dt">Downstream</span>
        <span className="dd">
          {down.length ? down.map(link) : <span className="k-meta">{input ? "No step reads it yet" : "Nothing reads it yet"}</span>}
        </span>
      </div>
    </Acc>
  );
}
