// Inputs, Steps, Outputs, Checks. In M1 only Inputs has cards: the tables, read straight from the server.
import { Tooltip } from "@mantine/core";
import type { DragEvent } from "react";

import { I } from "../base/icons";
import { Upload } from "./Upload";

type Props = React.ComponentProps<typeof Upload> & { onShowChecks: (show: boolean) => void };

const COLUMNS: [string, string, number][] = [
  ["table", "Inputs", 1],
  ["transform", "Steps", 3],
  ["save", "Outputs", 5],
];

export function Page({ onShowChecks, ...upload }: Props) {
  const { showChecks, onFiles } = upload;
  const drop = (e: DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files.length) onFiles(Array.from(e.dataTransfer.files));
  };
  return (
    <section
      className={"rows-sec" + (showChecks ? "" : " no-tests")}
      onDragOver={(e) => e.preventDefault()}
      onDrop={drop}
    >
      <div className="g-head g-grid">
        {COLUMNS.map(([icon, label, column]) => (
          <div key={label} className="c" style={{ gridColumn: column }}>
            <span className="k-ic">
              <I n={icon} s={14} />
            </span>
            {label}
          </div>
        ))}
        {showChecks ? (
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
      <Upload {...upload} />
    </section>
  );
}
