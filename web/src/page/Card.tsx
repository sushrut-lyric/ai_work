// One card for an input: its name, then one grey line of facts. Click to read it below.
import { plural } from "../base/format";
import type { Table } from "../types";
import { CardMarks } from "./CardMarks";
import { classes, handlers, type Look } from "./look";

export function Card({ table, look }: { table: Table; look: Look }) {
  const name = look.names === "desc" ? table.name : table.table;
  return (
    <div data-el={table.id} className={classes(look, table.id, "", false)} {...handlers(look, table.id)}>
      <div className="r1">
        <span className="t">{name}</span>
        <span className="mk">
          <CardMarks look={look} id={table.id} mark={null} ready />
        </span>
      </div>
      <div className="r2">
        <span className="k-meta num">{plural(table.rows, "row")}</span>
      </div>
    </div>
  );
}
