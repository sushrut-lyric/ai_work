// Details of one input on the right: where it came from, its two names, its rows, its columns.
import { Tooltip } from "@mantine/core";
import { useState } from "react";

import { plural } from "../base/format";
import { I } from "../base/icons";
import type { Names } from "../page/Card";
import type { Table } from "../types";
import { Acc } from "./Acc";

type Props = { table: Table; names: Names; onClose: () => void; onDelete: (table: Table) => void };

const snake = (label: string) => label.toLowerCase().replace(/[^a-z0-9]+/g, "_");

export function Details({ table, names, onClose, onDelete }: Props) {
  const [columnsOpen, setColumnsOpen] = useState(true);
  const title = names === "desc" ? table.name : table.table;
  const other = names === "desc" ? table.table : table.name;
  return (
    <aside id="details" className="dpanel" style={{ width: 340 }}>
      <div className="d-top">
        <span className="k-meta">From {table.file}</span>
        <span className="d-act">
          <Tooltip label="Close details. Click the card to open them again" withArrow openDelay={300}>
            <button id="details-close" className="iconbtn sm" onClick={onClose}>
              <I n="close" s={10} />
            </button>
          </Tooltip>
        </span>
      </div>
      <div className="d-body">
        <h2 className="d-title">
          <span className="mono">{title}</span>
        </h2>
        <div className={"d-nmrow" + (names === "table" ? " d-plain" : "")}>
          <span className={names === "table" ? "" : "mono d-nm fixed"}>{other}</span>
        </div>
        <div className="d-meta">
          <span className="k-tag">Input</span>
          <span className="num">{plural(table.rows, "row")}</span>
        </div>
        <button id="delete-table" className="k-link k-meta" style={{ marginTop: 8 }} onClick={() => onDelete(table)}>
          Delete this table
        </button>
        <Acc
          id="sec-cols"
          name="Columns"
          sum={plural(table.columns.length, "column")}
          open={columnsOpen}
          onToggle={() => setColumnsOpen(!columnsOpen)}
        >
          {table.columns.map((c) => (
            <div key={c.name} className="k-in">
              <span>
                <span className="mono">{c.name}</span>
                {snake(c.label) !== c.name && <span className="k-meta hdr">{c.label}</span>}
              </span>
              <span className="n">{c.type}</span>
            </div>
          ))}
        </Acc>
      </div>
    </aside>
  );
}
