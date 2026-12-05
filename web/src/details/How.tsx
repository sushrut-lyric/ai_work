// How: the plain lines of a step. A click on a line shows its piece of SQL. In a draft, each line is marked.
import { Fragment } from "react";

import { plural } from "../base/format";
import { I } from "../base/icons";
import { At, Mark } from "../base/marks";
import type { AtLook } from "../page/look";
import { refLine } from "../page/elements";
import type { PartDiff, StepView } from "../types";
import { Acc } from "./Acc";
import { CodeLines } from "./CodeLines";

type Props = {
  step: StepView;
  draft: boolean;
  at: AtLook | null;
  parts: number[];
  allCode: boolean;
  onPart: (i: number) => void;
  onAllCode: () => void;
  section: { open: boolean; onToggle: () => void };
};

/** A modified line: the SQL before, then the SQL now. */
function Diff({ was, now }: { was: string; now: string }) {
  return (
    <div className="codewrap diff">
      {was.split("\n").map((l, k) => (
        <div key={"d" + k} className="cl del">
          <span className="ln">-</span>
          <span>{l}</span>
        </div>
      ))}
      {now.split("\n").map((l, k) => (
        <div key={"a" + k} className="cl add">
          <span className="ln">+</span>
          <span>{l}</span>
        </div>
      ))}
    </div>
  );
}

export function How({ step, draft, at, parts, allCode, onPart, onAllCode, section }: Props) {
  const rows: PartDiff[] = draft && step.was?.parts ? step.was.parts : step.parts.map((p) => ({ mark: "same", ...p }));
  const changed = rows.filter((r) => r.mark !== "same").length;
  let line = 1; // the line number in the whole query, which the pieces together are
  let n = 0;
  return (
    <Acc
      id="sec-how"
      name="How"
      sum={plural(rows.filter((r) => r.line && r.mark !== "deleted").length, "line") + (changed ? ` · ${changed} changed` : "")}
      {...section}
      right={
        <button id="all-code" className="ai-btn" onClick={onAllCode}>
          <I n="code" s={12} />
          {allCode ? "Hide code" : "All code"}
        </button>
      }
    >
      {rows.map((r, i) => {
        const start = line;
        if (r.mark !== "deleted") line += r.sql.split("\n").length;
        const on = allCode || parts.includes(i);
        if (!r.line) {
          return allCode ? (
            <div key={i} className="how-code">
              <CodeLines text={r.sql} start={start} glue />
            </div>
          ) : null;
        }
        if (r.mark !== "deleted") n += 1;
        const item = refLine(step, n);
        return (
          <Fragment key={i}>
            <div className={"how-line " + r.mark + (on ? " on" : "")} onClick={() => onPart(i)}>
              <span className="how-n">{r.mark === "deleted" ? "" : n}</span>
              <span className="tx">
                {r.mark === "deleted" ? <s>{r.line}</s> : r.line}
                {r.mark === "modified" && r.was_line && r.was_line !== r.line && <span className="how-was">{r.was_line}</span>}
              </span>
              {r.mark !== "same" ? (
                <span className="how-mk">
                  <Mark kind={r.mark} s={13} />
                </span>
              ) : (
                at && <At item={item} on={at.keys.includes(item.key)} onToggle={at.toggle} />
              )}
            </div>
            {on && (
              <div className="how-code">
                {r.mark === "modified" && r.was_sql !== undefined ? <Diff was={r.was_sql} now={r.sql} /> : <CodeLines text={r.sql} start={start} />}
              </div>
            )}
          </Fragment>
        );
      })}
    </Acc>
  );
}
