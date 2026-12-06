// A built note: one group for each output, the tables not used, and the lines between cards.
import { Slot } from "../base/parts";
import type { ReactNode } from "react";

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
  confirm: ReactNode; // asks before a file replaces a table, in place of Add table
};

export function Built({ note, look, shut, onToggle, loading, onAdd, showChecks, confirm }: Props) {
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
            {confirm}
            {!confirm && (look.edit || loading) && (
              <Slot
                id="add-table"
                label={loading ? "Loading" : "Add table"}
                hint="Upload another file. It becomes one more table, not used until a step reads it"
                disabled={loading}
                onClick={onAdd}
              />
            )}
          </div>
        </div>
      </div>
      <Lines path={look.path} />
    </div>
  );
}
