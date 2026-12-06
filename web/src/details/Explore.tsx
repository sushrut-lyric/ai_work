// Explore, under the page: Each column first, for every table, then the builder's own visuals and Add a visual.
import { useEffect, useState } from "react";

import { api } from "../api";
import { Slot } from "../base/parts";
import type { ColumnProfile, Visual as VisualData, VisualForm as Form } from "../types";
import { Visual, Columns } from "./Visual";
import { VisualForm } from "./VisualForm";

type Props = {
  id: string; // the card: an input, a step or an output
  stamp: string; // changes when the note does, so what was read before is read again
  say: (text: string, undo?: (() => void) | null) => void; // the toast, with Undo
};

type Got = { key: string; profile: ColumnProfile[] | null; visuals: VisualData[] };

export function Explore({ id, stamp, say }: Props) {
  const key = `${id}:${stamp}`;
  const [got, setGot] = useState<Got | null>(null);
  const [form, setForm] = useState(false);
  useEffect(() => {
    let current = true;
    Promise.all([api.profile(id).catch(() => null), api.visuals().catch(() => [])]).then(
      ([profile, visuals]) => current && setGot({ key, profile, visuals }),
    );
    return () => {
      current = false;
    };
  }, [key, id]);
  const data = got && got.key === key ? got : null;
  if (!data) return <div className="k-meta" style={{ padding: "8px 0" }}>Loading</div>;
  const keep = (visuals: VisualData[]) => setGot({ ...data, visuals });
  const add = async (f: Form) => {
    try {
      const made = await api.putVisual(f);
      keep(made.visuals);
      setForm(false);
      say(`Added "${f.title}" to Explore. The note did not change.`, () => void remove(made.id, false));
    } catch (failure) {
      say((failure as Error).message);
    }
  };
  const remove = async (vid: string, tell = true) => {
    const gone = await api.deleteVisual(vid);
    keep(gone.visuals);
    const { id: _, ...back } = gone.removed;
    if (tell) say(`Removed "${back.title}".`, () => void add(back));
  };
  const mine = data.visuals.filter((v) => v.on === id);
  return (
    <div id="explore" className="px-explore">
      {data.profile ? <Columns profile={data.profile} /> : <div className="k-meta">The columns could not be read.</div>}
      {mine.map((v) => (
        <Visual key={v.id} v={v} onRemove={() => void remove(v.id)} />
      ))}
      {data.profile &&
        (form ? (
          <VisualForm on={id} profile={data.profile} onAdd={(f) => void add(f)} onCancel={() => setForm(false)} />
        ) : (
          <div className="px-vis add">
            <Slot id="add-visual" label="Add a visual" hint="A KPI, a bar or a pivot on this table. You pick from its columns. No SQL, no agent" onClick={() => setForm(true)} />
          </div>
        ))}
    </div>
  );
}
