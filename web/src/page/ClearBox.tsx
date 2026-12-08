// The confirm before Clear this note: everything in the note goes, and it cannot be undone.
import { Button } from "@mantine/core";

import { plural } from "../base/format";

type Props = { tables: number; onYes: () => void; onNo: () => void };

export function ClearBox({ tables, onYes, onNo }: Props) {
  return (
    <div id="clear-box" className="px-modal" onClick={onNo}>
      <div className="px-box" onClick={(e) => e.stopPropagation()}>
        <div className="k-h2" style={{ margin: 0 }}>
          Clear this note?
        </div>
        <div className="k-meta" style={{ margin: "6px 0 12px", lineHeight: 1.5 }}>
          Its steps, checks, versions, visuals and chat go, and its {plural(tables, "table")}. The note stays, empty, with its name. This cannot be
          undone.
        </div>
        <div className="cmp-foot">
          <Button size="compact-xs" variant="default" ml="auto" onClick={onNo}>
            Cancel
          </Button>
          <Button id="clear-yes" size="compact-xs" variant="filled" color="dark" onClick={onYes}>
            Clear note
          </Button>
        </div>
      </div>
    </div>
  );
}
