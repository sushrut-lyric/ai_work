// One card for an input: its name, then one grey line of facts. Click to read it below.
import { Tooltip } from "@mantine/core";

import { I } from "../base/icons";
import { plural } from "../base/format";
import type { Table } from "../types";
import { CardMarks } from "./CardMarks";
import { classes, followFact, handlers, type Look } from "./look";

export function Card({ table, look }: { table: Table; look: Look }) {
  const name = look.names === "desc" ? table.name : table.table;
  return (
    <div data-el={table.id} className={classes(look, table.id, "", false)} {...handlers(look, table.id)}>
      <div className="r1">
        <span className="t">{name}</span>
        <span className="mk">
          <CardMarks look={look} id={table.id} mark={null} ready />
          <Remove table={table} look={look} />
        </span>
      </div>
      <div className="r2">
        <span className="k-meta num">{followFact(look, table.id, table.id, table.rows) ?? plural(table.rows, "row")}</span>
      </div>
    </div>
  );
}

/** × deletes the table with Undo. Off while a step reads it, and the tooltip says which (G5). */
function Remove({ table, look }: { table: Table; look: Look }) {
  if (!look.tables) return null;
  const { remove } = look.tables;
  const readers = look.tables.readers(table.id);
  const one = readers.length === 1;
  const tip = readers.length
    ? `${readers.join(", ")} ${one ? "reads" : "read"} this table. Change ${one ? "that step" : "those steps"} first`
    : "Delete this table. Undo is offered";
  return (
    <Tooltip label={tip} withArrow openDelay={300} multiline maw={260}>
      <button
        id={"rm-" + table.id}
        className={"ask rm" + (readers.length ? " off" : "")}
        onClick={(e) => {
          e.stopPropagation();
          if (!readers.length) remove(table.id, table.name);
        }}
      >
        <I n="close" s={9} />
      </button>
    </Tooltip>
  );
}
