// The database's comparison of an output: with now (a draft) or with the last run (Run on new data).
import { fmt } from "../base/format";
import { Sub } from "../base/parts";
import type { Compare } from "../types";
import { Acc } from "./Acc";

type Section = { open: boolean; onToggle: () => void };
export type Side = "before" | "after";

/** The words for each side, as the tabs under the page say them too. */
export function sideWords(c: Compare): Record<Side, string> {
  return c.with === "now" ? { before: "now", after: "in the draft" } : { before: "in the last run", after: "in this run" };
}

export function Compared({ compare: c, section, onSide }: { compare: Compare; section: Section; onSide: (side: Side) => void }) {
  const words = sideWords(c);
  const sum = c.same ? "same rows" : `${fmt(c.only_before + c.only_after)} rows differ`;
  return (
    <Acc id="sec-cmp" name={`Compared with ${c.with}`} sum={sum} {...section}>
      {c.same ? (
        <div className="px-line">
          <Sub n="tick" s={12} />
          <span>Same rows: {fmt(c.rows_after)} on both sides, none different. Compared row by row in the database.</span>
        </div>
      ) : (
        <>
          <div className="k-in">
            <span>Rows {words.before}</span>
            <span className="n">{fmt(c.rows_before)}</span>
          </div>
          <div className="k-in">
            <span>Rows {words.after}</span>
            <span className="n">{fmt(c.rows_after)}</span>
          </div>
          <div id="cmp-before" className="k-in click" onClick={() => onSide("before")}>
            <span>Only {words.before}</span>
            <span className="n">{fmt(c.only_before)} rows</span>
          </div>
          <div id="cmp-after" className="k-in click" onClick={() => onSide("after")}>
            <span>Only {words.after}</span>
            <span className="n">{fmt(c.only_after)} rows</span>
          </div>
          {c.columns_added.length > 0 && (
            <div className="k-in">
              <span>Columns added</span>
              <span className="n mono">{c.columns_added.join(", ")}</span>
            </div>
          )}
          {c.columns_removed.length > 0 && (
            <div className="k-in">
              <span>Columns removed</span>
              <span className="n mono">{c.columns_removed.join(", ")}</span>
            </div>
          )}
        </>
      )}
    </Acc>
  );
}
