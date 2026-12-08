// The table tools on the right of the table under the page: Clear all filters, then columns, sort,
// filter and download. A lens, not a change: nothing here touches the note or asks the agent.
import { Button, Tooltip } from "@mantine/core";
import { useState } from "react";

import { I } from "../base/icons";
import type { Lens, LensRule } from "../types";
import { lensOn, noLens } from "./lens";
import { ColumnsPop, FilterPop, SortPop, type Col } from "./LensPops";
import { Added, NewCheck } from "./NewCheck";
import type { CheckHere } from "./Visual";

type Props = {
  cols: Col[];
  lens: Lens;
  set: (lens: Lens) => void;
  locked: LensRule[]; // the rules what is followed puts on this table
  line: string | null; // what is followed, in words, when it is no rule on this table (G7)
  keep: (() => void) | null; // Make it a step: fills the ask box. null when the note cannot change now
  onDownload: () => void;
  check: CheckHere | null; // G12: the filter made a check, that no row matches it
};

export function TableTools({ cols, lens, set, locked, line, keep, onDownload, check }: Props) {
  const [open, setOpen] = useState<"cols" | "sort" | "filter" | "check" | null>(null);
  const [added, setAdded] = useState<string | null>(null);
  const pop = (id: "cols" | "sort" | "filter") => (e: { stopPropagation: () => void }) => {
    e.stopPropagation();
    setOpen(open === id ? null : id);
  };
  const hidden = lens.hide.length;
  const sorts = lens.sort.length;
  const rules = lens.filter.rules.length + locked.length + (line ? 1 : 0);
  const close = () => setOpen(null);
  const mine = lens.filter.rules.length > 0 && !locked.length && !line; // only the builder's own rules make a step or a check
  return (
    <span className="tt-bar" onClick={(e) => e.stopPropagation()}>
      {lensOn(lens) && (
        <button id="tt-clear" className="tt-link" onClick={() => { set(noLens()); close(); }}>
          Clear all filters
        </button>
      )}
      <button id="tt-cols" className={"tt-btn" + (hidden ? " on" : "")} onClick={pop("cols")}>
        {hidden ? `${cols.length - hidden} of ${cols.length}` : cols.length} columns
        <I n="chevDown" s={10} />
      </button>
      <Tooltip label="Sort" withArrow openDelay={300}>
        <button id="tt-sort" className={"tt-btn" + (sorts ? " on" : " icon")} onClick={pop("sort")}>
          <I n="sort" s={13} />
          {sorts ? `(${sorts})` : ""}
        </button>
      </Tooltip>
      <Tooltip label="Filter" withArrow openDelay={300}>
        <button id="tt-filter" className={"tt-btn" + (rules ? " on" : " icon")} onClick={pop("filter")}>
          <I n="filter" s={13} />
          {rules ? `(${rules})` : ""}
        </button>
      </Tooltip>
      <Tooltip label="Download as CSV" withArrow openDelay={300}>
        <button id="tt-down" className="tt-btn icon" onClick={onDownload}>
          <I n="download" s={13} />
        </button>
      </Tooltip>
      {open === "cols" && <ColumnsPop cols={cols} lens={lens} set={set} close={close} />}
      {open === "sort" && <SortPop cols={cols} lens={lens} set={set} close={close} />}
      {open === "filter" && (
        <FilterPop cols={cols} lens={lens} set={set} close={close} locked={locked} line={line} keep={mine ? keep : null} check={mine && check ? () => { setAdded(null); setOpen("check"); } : null} />
      )}
      {open === "check" && check && (
        <div className="tt-pop" onClick={(e) => e.stopPropagation()}>
          {added ? (
            <Added id={added} look={check.look} />
          ) : (
            <NewCheck on={check.on} rule={{ kind: "no_match", filter: lens.filter }} where={check.where} look={check.look} onDone={(id) => (id ? setAdded(id) : close())} />
          )}
        </div>
      )}
    </span>
  );
}

/** A column header with what the lens does to it: a funnel if a rule reads it, an arrow if it is sorted on. */
export function LensMark({ lens, column, locked }: { lens: Lens; column: string; locked: LensRule[] }) {
  const s = lens.sort.find((x) => x.column === column);
  const f = lens.filter.rules.some((r) => r.column === column) || locked.some((r) => r.column === column);
  if (!f && !s) return null;
  return (
    <span className="tt-mark">
      {f && <I n="filter" s={10} />}
      {s && <I n={s.dir === "desc" ? "arrowDown" : "arrowUp"} s={10} />}
    </span>
  );
}

/** Nothing passes: said in the middle of the table, with the one way out. */
export function NoMatch({ onClear }: { onClear: () => void }) {
  return (
    <div className="tt-none">
      <div>No rows match the filters</div>
      <Button id="tt-none-clear" size="compact-xs" variant="default" onClick={onClear}>
        Clear filters
      </Button>
    </div>
  );
}
