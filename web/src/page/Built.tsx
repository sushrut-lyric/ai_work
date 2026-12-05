// A built note: one group for each output, the tables not used, and the lines between cards.
import { Tooltip } from "@mantine/core";

import { I } from "../base/icons";
import type { NoteView } from "../types";
import { Card } from "./Card";
import { Group } from "./Group";
import { Lines } from "./Lines";
import type { Look } from "./look";

type Props = {
  note: NoteView;
  look: Look;
  shut: string[];
  onToggle: (group: string) => void;
  loading: boolean;
  onAdd: () => void;
  showChecks: boolean;
  onAddCheck: () => void;
};

export function Built({ note, look, shut, onToggle, loading, onAdd, showChecks, onAddCheck }: Props) {
  const spare = note.inputs.filter((t) => !t.used);
  return (
    <div id="groups">
      {note.groups.map((g) => (
        <Group
          key={g.id}
          note={note}
          group={g}
          look={look}
          shut={shut.includes(g.id)}
          onToggle={() => onToggle(g.id)}
          showChecks={showChecks}
          onAddCheck={onAddCheck}
        />
      ))}
      <div id="g-spare" className="px-spareblock">
        {spare.length > 0 && (
          <div className="g-label px-spare">
            <span className="nm">Tables not used yet</span>
          </div>
        )}
        <div className="g-grid">
          <div className="g-imp" style={{ gridColumn: 1 }}>
            {spare.map((t) => (
              <Card key={t.id} table={t} look={look} />
            ))}
            <Tooltip label="Upload another file. It becomes one more table, not used until a step reads it" withArrow openDelay={400} multiline w={230}>
              <button
                id="add-table"
                className="add-logic slim"
                disabled={loading}
                onClick={(e) => {
                  e.stopPropagation();
                  onAdd();
                }}
              >
                <I n="plus" s={12} />
                {loading ? "Loading" : "Add table"}
              </button>
            </Tooltip>
          </div>
        </div>
      </div>
      <Lines path={look.path} />
    </div>
  );
}
