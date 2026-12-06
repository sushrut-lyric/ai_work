// Under the page: the first 100 rows of the selected card, with the type of each column, and Explore.
import { Tooltip } from "@mantine/core";
import { useEffect, useState } from "react";

import { api } from "../api";
import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import { stateOf, type El } from "../page/elements";
import type { RowsView } from "../types";
import type { Tab } from "../useView";
import { sideWords } from "./Compared";
import { Explore } from "./Explore";

const SHOWN = 100;

type Props = {
  el: El;
  name: string;
  stamp: string; // changes when the note does, so rows read before are read again
  folded: boolean;
  onFold: (folded: boolean) => void;
  tab: Tab;
  onTab: (tab: Tab) => void;
  say: (text: string, undo?: (() => void) | null) => void;
};

type Got = { key: string; rows: RowsView | null };

function ready(el: El): boolean {
  const state = stateOf(el);
  return el.kind === "check" ? state === "passed" || state === "failed" : state === "ran" || state === "reused";
}

/** Data and Explore, and for an output whose comparison found rows that differ, the rows only each
side has. A check has only the rows that break it. */
function tabsOf(el: El): [Tab, string][] {
  if (el.kind === "check") return [["data", "Data"]];
  const c = el.kind === "output" ? el.x.compare : null;
  const both: [Tab, string][] = [["data", "Data"], ["explore", "Explore"]];
  if (!c || c.same) return both;
  const words = sideWords(c);
  return [...both, ["before", `Only ${words.before}`], ["after", `Only ${words.after}`]];
}

export function TableBelow({ el, name, stamp, folded, onFold, tab: asked, onTab, say }: Props) {
  const [got, setGot] = useState<Got | null>(null);
  const tabs = tabsOf(el);
  const tab = tabs.some(([t]) => t === asked) ? asked : "data";
  const key = `${el.id}:${stamp}:${tab}`;
  const can = ready(el);
  useEffect(() => {
    if (!can || tab === "explore") return;
    let current = true;
    const read =
      tab !== "data" ? api.compareRows(el.id, tab) : el.kind === "input" ? api.rows(el.id) : api.elementRows(el.id);
    read.then(
      (rows) => current && setGot({ key, rows }),
      () => current && setGot({ key, rows: null }),
    );
    return () => {
      current = false;
    };
  }, [key, can, el.id, el.kind, tab]);
  if (!can) {
    const running = stateOf(el) === "running";
    const broke = el.kind === "check" && stateOf(el) === "error";
    return (
      <div id="bottom" className="preview short">
        <div className="pv-h" style={{ gap: 16 }}>
          <b>{name}</b>
          <span className="k-meta">
            {broke ? "This check could not run, so no rows are shown. Its query is in Details." : running ? "Running." : "Planned. No rows until it has run."}
          </span>
        </div>
      </div>
    );
  }
  const data = got && got.key === key ? got : null; // rows belong to one card: never draw the last one's
  return (
    <div id="bottom" className={"preview" + (folded ? " min short" : "")} style={folded ? undefined : { height: 236 }}>
      <div className="pv-h" style={{ gap: 16 }} onClick={() => folded && onFold(false)}>
        <b>{name}</b>
        {tabs.length > 1 && (
          <span className="px-tabs" onClick={(e) => e.stopPropagation()}>
            {tabs.map(([id, words]) => (
              <button
                key={id}
                id={"bt-" + id}
                className={"px-tab" + (tab === id ? " on" : "")}
                onClick={() => {
                  onTab(id);
                  onFold(false);
                }}
              >
                {words}
              </button>
            ))}
          </span>
        )}
        {el.kind === "check" && <span className="k-meta">Rows that break it</span>}
        {data?.rows && (
          <span className="k-meta num">
            {el.kind === "check" && data.rows.total === 0
              ? "No rows. The check passed."
              : `${plural(data.rows.total, "row")} · ${plural(data.rows.columns.length, "column")} · showing the first ${fmt(Math.min(SHOWN, data.rows.total))}`}
          </span>
        )}
        <Tooltip label={folded ? "Open the table" : "Fold the table"} withArrow openDelay={300}>
          <button
            id="bot-fold"
            className="iconbtn sm"
            style={{ marginLeft: "auto" }}
            onClick={(e) => {
              e.stopPropagation();
              onFold(!folded);
            }}
          >
            <I n={folded ? "chevUp" : "chevDown"} s={12} />
          </button>
        </Tooltip>
      </div>
      {!folded && (
        <div className="pv-b">
          {tab === "explore" ? (
            <Explore id={el.id} stamp={stamp} say={say} />
          ) : !data ? (
            <div className="k-meta" style={{ padding: "8px 0" }}>
              Loading
            </div>
          ) : !data.rows ? (
            <div className="k-meta" style={{ padding: "8px 0" }}>
              The rows could not be read. Click the card again to retry.
            </div>
          ) : el.kind === "check" && data.rows.total === 0 ? (
            <div className="k-meta" style={{ padding: "8px 0" }}>
              No row breaks this check.
            </div>
          ) : (
            <table className="pv">
              <thead>
                <tr>
                  {data.rows.columns.map((c) => (
                    <th key={c.name}>
                      {c.name}
                      <span className="ty">{c.type}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.rows.rows.map((row, i) => (
                  <tr key={i}>
                    {row.map((value, j) => (
                      <td key={j} className={value === null ? "blank" : ""}>
                        {value === null ? "null" : value}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
