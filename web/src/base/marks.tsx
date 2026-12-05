// One mark for each kind of change, the same on a card, in the tray, in Details and on a How line, and @.
import { Tooltip } from "@mantine/core";

import type { Attached, Counts, Mark as MarkKind } from "../types";
import { I } from "./icons";

const MARK_WORD: Record<MarkKind, string> = { added: "Added", modified: "Modified", deleted: "Deleted" };
const KINDS: MarkKind[] = ["added", "modified", "deleted"];

export const Mark = ({ kind, s = 14 }: { kind: MarkKind; s?: number }) => (
  <Tooltip label={MARK_WORD[kind]} withArrow openDelay={250}>
    <span className={"mark " + kind}>
      <I n={kind} s={s} />
    </span>
  </Tooltip>
);

export const MarkCounts = ({ c, words }: { c: Pick<Counts, MarkKind>; words?: boolean }) => (
  <span className="marks">
    {KINDS.filter((k) => c[k]).map((k) => (
      <span key={k} className="mkc">
        <span className={"mark " + k}>
          <I n={k} s={13} />
        </span>
        <span className="mkc-n">{c[k]}</span>
        {words && <span className="w">{k}</span>}
      </span>
    ))}
  </span>
);

export type AtProps = { item: Attached; on: boolean; onToggle: (item: Attached) => void };

/** Point at this for the agent. Shown only when an ask can be sent. */
export const At = ({ item, on, onToggle }: AtProps) => (
  <Tooltip label={on ? "In the chat. Click to take it out" : "Ask the agent about this"} withArrow openDelay={400}>
    <button
      className={"ask" + (on ? " on" : "")}
      onClick={(e) => {
        e.stopPropagation();
        onToggle(item);
      }}
    >
      <I n="at" s={12} />
    </button>
  </Tooltip>
);
