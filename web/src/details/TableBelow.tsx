// Under the page: the first 100 rows of the selected table, with the type of each column.
import { Tooltip } from "@mantine/core";
import { useEffect, useState } from "react";

import { api } from "../api";
import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import type { RowsView, Table } from "../types";

const SHOWN = 100;

type Props = { table: Table; name: string; folded: boolean; onFold: (folded: boolean) => void };

export function TableBelow({ table, name, folded, onFold }: Props) {
  const [got, setGot] = useState<{ id: string; rows: RowsView | null; failed: boolean } | null>(null);
  useEffect(() => {
    let current = true;
    api.rows(table.id).then(
      (rows) => current && setGot({ id: table.id, rows, failed: false }),
      () => current && setGot({ id: table.id, rows: null, failed: true }),
    );
    return () => {
      current = false;
    };
  }, [table.id]);
  const data = got && got.id === table.id ? got : null; // rows belong to one card: never draw the last one's
  return (
    <div id="bottom" className={"preview" + (folded ? " min short" : "")} style={folded ? undefined : { height: 236 }}>
      <div className="pv-h" style={{ gap: 16 }} onClick={() => folded && onFold(false)}>
        <b>{name}</b>
        {data?.rows && (
          <span className="k-meta num">
            {plural(data.rows.total, "row")} · {plural(data.rows.columns.length, "column")} · showing the first{" "}
            {fmt(Math.min(SHOWN, data.rows.total))}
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
