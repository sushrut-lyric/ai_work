// How: the plain lines of a step. A click on a line shows its piece of SQL. All code shows the whole query.
import { Fragment } from "react";

import { plural } from "../base/format";
import { I } from "../base/icons";
import type { StepView } from "../types";
import { Acc } from "./Acc";
import { CodeLines } from "./CodeLines";

type Props = {
  step: StepView;
  parts: number[];
  allCode: boolean;
  onPart: (i: number) => void;
  onAllCode: () => void;
  section: { open: boolean; onToggle: () => void };
};

export function How({ step, parts, allCode, onPart, onAllCode, section }: Props) {
  const lines = step.parts.filter((p) => p.line).length;
  let line = 1; // the line number in the whole query, which the pieces together are
  let n = 0;
  return (
    <Acc
      id="sec-how"
      name="How"
      sum={plural(lines, "line")}
      {...section}
      right={
        <button id="all-code" className="ai-btn" onClick={onAllCode}>
          <I n="code" s={12} />
          {allCode ? "Hide code" : "All code"}
        </button>
      }
    >
      {step.parts.map((p, i) => {
        const at = line;
        line += p.sql.split("\n").length;
        const on = allCode || parts.includes(i);
        if (!p.line) {
          return allCode ? (
            <div key={i} className="how-code">
              <CodeLines text={p.sql} start={at} glue />
            </div>
          ) : null;
        }
        n += 1;
        return (
          <Fragment key={i}>
            <div className={"how-line same" + (on ? " on" : "")} onClick={() => onPart(i)}>
              <span className="how-n">{n}</span>
              <span className="tx">{p.line}</span>
            </div>
            {on && (
              <div className="how-code">
                <CodeLines text={p.sql} start={at} />
              </div>
            )}
          </Fragment>
        );
      })}
    </Acc>
  );
}
