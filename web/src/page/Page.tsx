// Inputs, Steps, Outputs. Before a note: the tables and empty columns. After: the built note.
import { Tooltip } from "@mantine/core";
import { useRef } from "react";
import type { DragEvent } from "react";

import { I } from "../base/icons";
import type { NoteView, Rejection, Table } from "../types";
import { Built } from "./Built";
import type { Look } from "./look";
import { Upload } from "./Upload";

type Props = {
  note: NoteView | null;
  tables: Table[];
  rejected: Rejection[];
  loading: boolean;
  loaded: boolean;
  look: Look;
  shut: string[];
  onToggle: (group: string) => void;
  showChecks: boolean;
  onShowChecks: (show: boolean) => void;
  onFiles: (files: File[]) => void;
  onAddCheck: () => void;
};

const COLUMNS: [string, string, number][] = [
  ["table", "Inputs", 1],
  ["transform", "Steps", 3],
  ["save", "Outputs", 5],
];

export function Page({ note, onShowChecks, onFiles, onAddCheck, ...rest }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const choose = () => input.current?.click();
  const checks = rest.showChecks;
  const drop = (e: DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files.length) onFiles(Array.from(e.dataTransfer.files));
  };
  return (
    <section
      className={"rows-sec" + (checks ? "" : " no-tests")}
      onDragOver={(e) => e.preventDefault()}
      onDrop={drop}
    >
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
      <div className="g-head g-grid">
        {COLUMNS.map(([icon, label, column]) => (
          <div key={label} className="c" style={{ gridColumn: column }}>
            <span className="k-ic">
              <I n={icon} s={14} />
            </span>
            {label}
          </div>
        ))}
        {checks ? (
            <div id="checks-head" className="c tc-h" style={{ gridColumn: 7 }}>
              <span className="k-ic">
                <I n="validate" s={14} />
              </span>
              Checks
              <Tooltip label="Hide the Checks column" withArrow openDelay={300}>
                <button id="checks-hide" className="iconbtn sm" style={{ marginLeft: "auto" }} onClick={() => onShowChecks(false)}>
                  <I n="eyeOff" s={13} />
                </button>
              </Tooltip>
            </div>
          ) : (
            <Tooltip label="Show the Checks column" withArrow openDelay={300}>
              <button id="checks-show" className="tc-show" onClick={() => onShowChecks(true)}>
                <I n="validate" s={13} />
                Checks
                <I n="eyeOpen" s={13} />
              </button>
            </Tooltip>
          )}
      </div>
      {note ? (
        <Built
          note={note}
          look={rest.look}
          shut={rest.shut}
          onToggle={rest.onToggle}
          loading={rest.loading}
          onAdd={choose}
          showChecks={checks}
          onAddCheck={onAddCheck}
        />
      ) : (
        <Upload
          tables={rest.tables}
          rejected={rest.rejected}
          loading={rest.loading}
          loaded={rest.loaded}
          look={rest.look}
          showChecks={checks}
          onChoose={choose}
        />
      )}
    </section>
  );
}
