// A built note: the inputs it reads, one card for each step in order, the outputs, and the tables not used.
import { Tooltip } from "@mantine/core";

import { I } from "../base/icons";
import type { NoteView } from "../types";
import { Card, type Names } from "./Card";
import { OutputCard, StepCard } from "./StepCard";

type Props = {
  note: NoteView;
  names: Names;
  selected: string | null;
  loading: boolean;
  onOpen: (id: string) => void;
  onAdd: () => void;
};

export function Built({ note, names, selected, loading, onOpen, onAdd }: Props) {
  const used = note.inputs.filter((t) => t.used);
  const spare = note.inputs.filter((t) => !t.used);
  const n = note.steps.length;
  const rowOf = (id: string) => note.steps.findIndex((s) => s.id === id) + 1;
  const stateOf = (id: string) => note.steps.find((s) => s.id === id)?.run.state ?? "planned";
  const tableOf = (id: string) => note.steps.find((s) => s.id === id)?.table ?? "";
  return (
    <div id="groups">
      <div className="g-block open">
        <div className="g-grid" style={{ gridTemplateRows: `repeat(${n}, auto) auto 1fr` }}>
          <div className="g-imp" style={{ gridColumn: 1, gridRow: `1 / span ${n + 2}` }}>
            {used.map((t) => (
              <Card key={t.id} table={t} names={names} selected={selected === t.id} onOpen={onOpen} />
            ))}
          </div>
          {note.steps.map((s) => (
            <div key={"b" + s.id} className="g-band" style={{ gridColumn: "3 / 6", gridRow: rowOf(s.id) }} />
          ))}
          {note.steps.map((s) => (
            <div key={s.id} className="g-cell" style={{ gridColumn: 3, gridRow: rowOf(s.id) }}>
              <StepCard step={s} names={names} />
            </div>
          ))}
          {note.outputs.map((o) => (
            <div key={o.id} className="g-cell g-out" style={{ gridColumn: 5, gridRow: rowOf(o.step) }}>
              <OutputCard output={o} state={stateOf(o.step)} tableOf={tableOf(o.step)} names={names} />
            </div>
          ))}
        </div>
      </div>
      <div id="g-spare" className="px-spareblock">
        {spare.length > 0 && (
          <div className="g-label px-spare">
            <span className="nm">Tables not used yet</span>
          </div>
        )}
        <div className="g-grid">
          <div className="g-imp" style={{ gridColumn: 1 }}>
            {spare.map((t) => (
              <Card key={t.id} table={t} names={names} selected={selected === t.id} onOpen={onOpen} />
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
    </div>
  );
}
