// Under the page: the first 100 rows of the selected card, with the type of each column.
import { Tooltip } from "@mantine/core";
import { useEffect, useState } from "react";

import { api } from "../api";
import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import type { El } from "../page/elements";
import type { RowsView } from "../types";

const SHOWN = 100;

type Props = {
  el: El;
  name: string;
  stamp: string; // changes when the note does, so rows read before are read again
  folded: boolean;
  onFold: (folded: boolean) => void;
};

type Got = { key: string; rows: RowsView | null };

function ready(el: El): boolean {
  if (el.kind === "input") return true;
  if (el.kind === "check") return el.x.run.state === "passed" || el.x.run.state === "failed";
  const state = (el.kind === "step" ? el.x : el.step).run.state;
  return state === "ran" || state === "reused";
}

export function TableBelow({ el, name, stamp, folded, onFold }: Props) {
  const [got, setGot] = useState<Got | null>(null);
  const key = `${el.id}:${stamp}`;
  const can = ready(el);
  useEffect(() => {
    if (!can) return;
    let current = true;
    const read = el.kind === "input" ? api.rows(el.id) : api.elementRows(el.id);
    read.then(
      (rows) => current && setGot({ key, rows }),
      () => current && setGot({ key, rows: null }),
    );
    return () => {
      current = false;
    };
  }, [key, can, el.id, el.kind]);
  if (!can) {
    const running = (el.kind === "step" ? el.x : el.kind === "output" ? el.step : el.kind === "check" ? el.x : null)?.run.state === "running";
    const broke = el.kind === "check" && el.x.run.state === "error";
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
          {!data ? (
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
