// The title of the note and what is in it. Before a note exists it counts the tables.
import { SegmentedControl, Tooltip } from "@mantine/core";

import { fmt, plural } from "../base/format";
import type { NoteView } from "../types";
import { checkTally } from "./CheckCard";
import type { Names } from "./elements";

type Props = {
  tables: number;
  note: NoteView | null;
  version: number | null;
  names: Names;
  onNames: (names: Names) => void;
  allOpen: boolean;
  onExpandAll: () => void;
};

function Facts({ tables, note, version }: Pick<Props, "tables" | "note" | "version">) {
  if (note) {
    const read = note.inputs.filter((t) => t.used).length;
    const tally = checkTally(note.checks);
    const lead = note.status === "building" ? "Building. " : "";
    return (
      <>
        {lead}
        <b>{fmt(note.steps.length)}</b> {note.steps.length === 1 ? "step" : "steps"},{" "}
        {plural(note.outputs.length, "output")}, from {plural(read, "table")}.
        {note.checks.length > 0 && ` ${plural(note.checks.length, "check")}${tally === "all passed" ? "" : `, ${tally}`}.`}
        {version ? ` Version ${version}.` : ""}
      </>
    );
  }
  if (tables) {
    return (
      <>
        <b>{fmt(tables)}</b> {tables === 1 ? "table" : "tables"}. Nothing is built yet.
      </>
    );
  }
  return <>A new note. Nothing here yet.</>;
}

export function Title({ tables, note, version, names, onNames, allOpen, onExpandAll }: Props) {
  return (
    <section id="title" className="k-title">
      <div style={{ minWidth: 0 }}>
        <h1>{note ? note.title : "Untitled transform"}</h1>
        <div className="k-facts">
          <Facts tables={tables} note={note} version={version} />
        </div>
      </div>
      <div className="k-title-r">
        {note && note.groups.length > 1 && (
          <button id="expand-all" className="k-link k-meta" onClick={onExpandAll}>
            {allOpen ? "Collapse all" : "Expand all"}
          </button>
        )}
        <Tooltip
          label="What a card is called: what it does, or the table it makes. Nothing else changes"
          withArrow
          openDelay={300}
        >
          <span id="names-sw" className="names-sw">
            <span className="k-meta">Show</span>
            <SegmentedControl
              size="xs"
              value={names}
              onChange={(value) => onNames(value as Names)}
              data={[
                { value: "desc", label: "Description" },
                { value: "table", label: "Table name" },
              ]}
            />
          </span>
        </Tooltip>
      </div>
    </section>
  );
}
