// The title of the note and what is in it. Before a note exists it counts the tables.
import { SegmentedControl, Tooltip } from "@mantine/core";

import { fmt } from "../base/format";
import type { Names } from "./Card";

type Props = { tables: number; names: Names; onNames: (names: Names) => void };

export function Title({ tables, names, onNames }: Props) {
  return (
    <section id="title" className="k-title">
      <div style={{ minWidth: 0 }}>
        <h1>Untitled transform</h1>
        <div className="k-facts">
          {tables ? (
            <>
              <b>{fmt(tables)}</b> {tables === 1 ? "table" : "tables"}.
              Nothing is built yet.
            </>
          ) : (
            "A new note. Nothing here yet."
          )}
        </div>
      </div>
      <div className="k-title-r">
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
