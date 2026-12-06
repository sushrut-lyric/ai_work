// Left out: for each table a step reads, its rows with no row in the step. One query by rule, no model.
import { useState } from "react";

import { fmt, plural } from "../base/format";
import type { LeftOut as Entry } from "../types";

type Props = { found: Entry[]; nameOf: (id: string) => string };

export function LeftOut({ found, nameOf }: Props) {
  const [i, setI] = useState(0);
  if (!found.length) return <div className="k-meta" style={{ padding: "6px 0" }}>This step reads no table.</div>;
  const p = found[Math.min(i, found.length - 1)];
  const from = nameOf(p.from);
  const total = p.total ?? 0;
  const words = !p.on.length
    ? `Rows of ${from} cannot be matched here. This step reads it inside a condition, or computes every column it takes from it. Ask the agent instead.`
    : total === 0
      ? `Every row of ${from} has a row in this step. Compared on ${p.on.join(", ")}.`
      : `${plural(total, "row")} of ${from} ${total === 1 ? "has" : "have"} no row in this step. Compared on ${p.on.join(", ")}. Showing the first ${fmt(Math.min(100, total))}.`;
  return (
    <div id="left-out">
      {found.length > 1 && (
        <div className="px-line" style={{ margin: "6px 0 0" }}>
          <span className="k-meta">Of</span>
          {found.map((q, j) => (
            <button key={q.from} className={"px-tab" + (j === i ? " on" : "")} onClick={() => setI(j)}>
              {nameOf(q.from)}
              {q.total ? ` · ${fmt(q.total)}` : ""}
            </button>
          ))}
        </div>
      )}
      <div className="k-meta" style={{ padding: "6px 0" }}>{words}</div>
      {p.on.length > 0 && total > 0 && (
        <table className="pv">
          <thead>
            <tr>{p.columns.map((c) => <th key={c}>{c}</th>)}</tr>
          </thead>
          <tbody>
            {p.rows.map((r, n) => (
              <tr key={n}>
                {r.map((v, j) => <td key={j} className={v === null ? "blank" : ""}>{v === null ? "null" : v}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
