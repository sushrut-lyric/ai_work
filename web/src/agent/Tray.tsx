// What waits for a decision, pinned above the box: the draft, what it changed, Accept and Reject.
import { Button } from "@mantine/core";
import { useState } from "react";

import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import { MarkCounts } from "../base/marks";
import { Sub, Warn } from "../base/parts";
import type { Compare, NoteView } from "../types";

type Line = { t: string; warn?: boolean; go?: string };

const KIND_WORD: Record<string, string> = { s: "step", o: "output", c: "check" };

/** The moves a draft makes that the builder should see: rows and checks, from the server's was. */
function linesOf(d: NoteView): Line[] {
  const lines: Line[] = [];
  if (d.counts?.affected) lines.push({ t: `${plural(d.counts.affected, "step")} downstream ran again` });
  d.outputs
    .filter((o) => o.mark !== "deleted")
    .forEach((o) => {
      if (o.mark === "added" && o.missing.length)
        lines.push({ warn: true, go: o.id, t: `${o.name}: ${o.missing.join(", ")} ${o.missing.length === 1 ? "has" : "have"} no source, left out` });
      if (o.compare) lines.push({ go: o.id, t: compareLine(o.name, o.compare) });
      else if (o.was && o.was.rows !== null) lines.push({ go: o.id, t: `${o.name}: ${plural(o.run.rows ?? 0, "row")}, was ${fmt(o.was.rows)}` });
    });
  d.checks
    .filter((c) => c.was && c.mark !== "deleted")
    .forEach((c) => {
      const failed = c.run.state === "failed";
      const was = c.was?.state === "failed" ? fmt(c.was.rows ?? 0) : "passing";
      lines.push({ warn: failed, go: c.id, t: `${c.title}: ${failed ? `fails on ${plural(c.run.rows ?? 0, "row")}` : "passes"}, was ${was}` });
    });
  return lines;
}

/** The database's comparison of an output with the current version, in words. */
function compareLine(name: string, c: Compare): string {
  const cols = [
    c.columns_added.length ? `columns added: ${c.columns_added.join(", ")}` : "",
    c.columns_removed.length ? `columns removed: ${c.columns_removed.join(", ")}` : "",
  ].filter(Boolean);
  if (c.same) return `${name}: same rows as now, ${fmt(c.rows_after)} compared`;
  const rows = `${name}: ${fmt(c.only_before)} rows only now, ${fmt(c.only_after)} only in the draft`;
  return [rows, ...cols].join("; ");
}

type Props = { draft: NoteView; busy: boolean; onSee: (id: string) => void; onDecide: (accept: boolean) => Promise<void> };

export function Tray({ draft, busy, onSee, onDecide }: Props) {
  const [open, setOpen] = useState(true);
  // One decision at a time: the buttons wait for the answer, so a second click cannot land on nothing.
  const [deciding, setDeciding] = useState(false);
  const decide = async (accept: boolean) => {
    setDeciding(true);
    try {
      await onDecide(accept);
    } finally {
      setDeciding(false);
    }
  };
  const cards = [...draft.steps, ...draft.outputs, ...draft.checks].filter((x) => x.mark);
  const counts = draft.counts ?? { added: 0, modified: 0, deleted: 0, affected: 0 };
  return (
    <div id="tray" className="tray">
      <div className="tr-h">
        <button className="tr-d" onClick={() => setOpen(!open)}>
          <Sub n={open ? "chevDown" : "chevronRight"} s={11} />
          <b>Draft</b>
        </button>
        <MarkCounts c={counts} />
        <span className="tr-a">
          <Button id="reject" size="compact-xs" variant="default" disabled={busy || deciding} onClick={() => void decide(false)}>
            Reject
          </Button>
          <Button id="accept" size="compact-xs" variant="filled" color="dark" disabled={busy || deciding} loading={deciding} onClick={() => void decide(true)}>
            Accept
          </Button>
        </span>
      </div>
      {open && (
        <div className="tr-l">
          {cards.map((x) => (
            <div key={x.id} className="tr-r">
              <button className="tr-n" onClick={() => onSee(x.id)}>
                <span className={"mark " + x.mark}>
                  <I n={x.mark ?? "added"} s={13} />
                </span>
                <span className="l">{"title" in x ? x.title : x.name}</span>
                <span className="k-meta">{KIND_WORD[x.id[0]] ?? ""}</span>
              </button>
            </div>
          ))}
          {linesOf(draft).map((l, i) => (
            <div key={i} className="tr-w in">
              {l.warn ? <Warn s={12} /> : <span style={{ width: 12 }} />}
              <span>
                {l.t}.
                {l.go && (
                  <>
                    {" "}
                    <button className="k-link" onClick={() => onSee(l.go ?? "")}>
                      See
                    </button>
                  </>
                )}
              </span>
            </div>
          ))}
          <div className="tr-w in k-meta">
            <span style={{ width: 12 }} />
            <span>It has run already. Accept makes it the current version. Ask again to change the draft.</span>
          </div>
        </div>
      )}
    </div>
  );
}
