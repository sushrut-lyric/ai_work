// One card for an input: its name, then one grey line of facts. Click to read it below.
import { plural } from "../base/format";
import type { Table } from "../types";

export type Names = "desc" | "table";

type Props = { table: Table; names: Names; selected: boolean; onOpen: (id: string) => void };

export function Card({ table, names, selected, onOpen }: Props) {
  return (
    <div
      data-el={table.id}
      className={"k-card" + (selected ? " sel" : "")}
      onClick={(e) => {
        e.stopPropagation();
        onOpen(table.id);
      }}
    >
      <div className="r1">
        <span className="t">{names === "desc" ? table.name : table.table}</span>
        <span className="mk" />
      </div>
      <div className="r2">
        <span className="k-meta num">{plural(table.rows, "row")}</span>
      </div>
    </div>
  );
}
