// Before there is a note: the tables on the left, and the empty columns the agent will fill.
import { Button, Tooltip } from "@mantine/core";
import { useRef } from "react";

import { I } from "../base/icons";
import type { Rejection, Table } from "../types";
import { Card, type Names } from "./Card";

type Props = {
  tables: Table[];
  rejected: Rejection[];
  loading: boolean;
  loaded: boolean;
  names: Names;
  selected: string | null;
  showChecks: boolean;
  onOpen: (id: string) => void;
  onFiles: (files: File[]) => void;
};

export function Upload({ tables, rejected, loading, loaded, names, selected, showChecks, onOpen, onFiles }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const choose = () => input.current?.click();
  const first = !tables.length && !loading && loaded;
  return (
    <div className="g-grid up-grid">
      <input
        ref={input}
        type="file"
        multiple
        accept=".csv,.xlsx,.xls"
        hidden
        onChange={(e) => {
          onFiles(Array.from(e.currentTarget.files ?? []));
          e.currentTarget.value = "";
        }}
      />
      <div className="g-imp" style={{ gridColumn: 1 }}>
        {tables.map((t) => (
          <Card key={t.id} table={t} names={names} selected={selected === t.id} onOpen={onOpen} />
        ))}
        {rejected.map((r) => (
          <div key={r.file} className="rej">
            <span className="k-ic">
              <I n="warn" s={13} />
            </span>
            <div>
              <div className="t">{r.file}</div>
              <div className="k-meta">{r.reason}</div>
            </div>
          </div>
        ))}
        {first ? (
          <div id="upload" className="drop" onClick={choose}>
            <span className="k-ic">
              <I n="upload" s={18} />
            </span>
            <div className="gh-t" style={{ color: "var(--other-text-highlight)" }}>
              Upload tables
            </div>
            <div className="k-meta">
              Drop CSV or XLSX files here, up to 20 MB each. Each file becomes one table.
            </div>
            <Button size="compact-xs" variant="filled" color="dark" mt={4}>
              Choose files
            </Button>
          </div>
        ) : (
          loaded && (
            <Tooltip label="Upload another file. It becomes one more table" withArrow openDelay={400} multiline w={230}>
              <button
                id="add-table"
                className="add-logic slim"
                disabled={loading}
                onClick={(e) => {
                  e.stopPropagation();
                  choose();
                }}
              >
                <I n="plus" s={12} />
                {loading ? "Loading" : "Add table"}
              </button>
            </Tooltip>
          )
        )}
      </div>
      <div style={{ gridColumn: 3 }}>
        <div className="ghost">
          <div className="gh-t">No steps yet</div>
          <div className="k-meta">The agent writes these from what you ask.</div>
        </div>
      </div>
      <div style={{ gridColumn: 5 }}>
        <div className="ghost">
          <div className="gh-t">No output yet</div>
          <div className="k-meta">The table you asked for.</div>
        </div>
      </div>
      {showChecks && (
        <div style={{ gridColumn: 7 }}>
          <div className="ghost">
            <div className="gh-t">No checks yet</div>
            <div className="k-meta">What must be true of the result. The agent writes them with the steps.</div>
          </div>
        </div>
      )}
    </div>
  );
}
