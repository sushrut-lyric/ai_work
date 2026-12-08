// The title of the note and what is in it. Before a note exists it counts the tables.
import { SegmentedControl, Tooltip } from "@mantine/core";

import type { ReactNode } from "react";

import { Editable } from "../base/Editable";
import { fmt, plural } from "../base/format";
import type { NoteView } from "../types";
import { checkTally } from "./CheckCard";
import { Find } from "./Find";
import type { Names } from "./elements";

type Props = {
  title: string; // the note's name, at any stage (G3)
  tables: number;
  note: NoteView | null;
  version: number | null;
  names: Names;
  onNames: (names: Names) => void;
  allOpen: boolean;
  onExpandAll: () => void;
  onRename: ((name: string) => Promise<boolean>) | null; // null while a name cannot be changed
  notesMenu: ReactNode;
  versionsMenu?: ReactNode; // the version and its list, when the note is built and nothing waits
  stale?: ReactNode; // the out of date bar, when a table changed since the run
  strip?: ReactNode; // the follow strip, while a row or a filter is followed back
  onFind: (id: string) => void;
};

function Facts({ tables, note, version, menu }: Pick<Props, "tables" | "note" | "version"> & { menu: boolean }) {
  if (note) {
    const read = note.inputs.filter((t) => t.used).length;
    const tally = checkTally(note.checks);
    const lead = note.status === "building" ? "Building. " : note.status === "plan" ? "A plan. Nothing has run. " : "";
    return (
      <>
        {lead}
        <b>{fmt(note.steps.length)}</b> {note.steps.length === 1 ? "step" : "steps"},{" "}
        {plural(note.outputs.length, "output")}, from {plural(read, "table")}.
        {note.checks.length > 0 && ` ${plural(note.checks.length, "check")}${tally === "all passed" ? "" : `, ${tally}`}.`}
        {version && note.status !== "plan" && !menu ? ` Version ${version}.` : ""}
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

export function Title({ title, tables, note, version, names, onNames, allOpen, onExpandAll, onRename, notesMenu, versionsMenu, stale, strip, onFind }: Props) {
  return (
    <section id="title" className="k-title">
      <div style={{ minWidth: 0 }}>
        <h1>
          <Editable id="note-title" value={title} can={onRename !== null} onSave={(name) => onRename?.(name)} />
        </h1>
        <div className="k-facts">
          <Facts tables={tables} note={note} version={version} menu={Boolean(versionsMenu)} />
        </div>
        {stale}
        {strip}
      </div>
      <div className="k-title-r">
        {note && note.groups.length > 1 && (
          <button id="expand-all" className="k-link k-meta" onClick={onExpandAll}>
            {allOpen ? "Collapse all" : "Expand all"}
          </button>
        )}
        {notesMenu}
        {versionsMenu}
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
        {note && <Find note={note} onOpen={onFind} />}
      </div>
    </section>
  );
}

/** The few words at the right of the header: where the note stands. */
export function stateWord(loaded: boolean, note: NoteView | null, version: number | null, tables: number): string {
  if (!loaded) return "Loading";
  if (note?.status === "plan") return "A plan, nothing run";
  if (note) return `Version ${version}${note.status === "building" ? ", building" : note.status === "draft" ? ", a draft waits" : ""}`;
  return tables ? `${plural(tables, "table")}, nothing built` : "New note";
}
