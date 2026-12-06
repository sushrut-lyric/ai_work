// The note is out of date: a table it reads was replaced. Run is the one solid button.
import { Button } from "@mantine/core";

import { Warn } from "../base/parts";
import type { Table } from "../types";

type Props = { stale: string[]; tables: Table[]; running: boolean; onRun: () => void };

export function Stale({ stale, tables, running, onRun }: Props) {
  const names = stale.map((id) => tables.find((t) => t.id === id)?.name ?? id);
  return (
    <div id="stale" className="px-stale">
      <Warn />
      <span>{names.join(", ")} changed since the last run. The rows on this page are from before.</span>
      <Button id="run" size="compact-xs" variant="filled" color="dark" disabled={running} onClick={onRun}>
        {running ? "Running" : "Run"}
      </Button>
    </div>
  );
}
