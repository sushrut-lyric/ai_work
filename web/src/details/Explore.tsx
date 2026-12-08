// Explore, under the page: Each column first, for every table, then the builder's own visuals and Add a visual.
import { useEffect, useRef, useState } from "react";

import { api } from "../api";
import { Slot } from "../base/parts";
import type { AtLook } from "../page/look";
import type { ColumnProfile, Visual as VisualData, VisualForm as Form } from "../types";
import { Visual, Columns, type CheckHere } from "./Visual";
import { VisualForm } from "./VisualForm";

type Props = {
  id: string; // the card: an input, a step or an output
  stamp: string; // changes when the note does, so what was read before is read again
  say: (text: string, undo?: (() => void) | null) => void; // the toast, with Undo
  at: AtLook | null; // @ on a visual, null while an ask cannot be sent
  onBar: (column: string, value: string | number | null) => void; // a bar's value filters the Data tab
  check: CheckHere | null; // G12: + Check on a column and Make it a check on a KPI or a bar
};

type Got = { key: string; profile: ColumnProfile[] | null; visuals: VisualData[] };

export function Explore({ id, stamp, say, at, onBar, check }: Props) {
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
  const fresh = useFresh(data?.visuals ?? null);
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
  const rename = async (vid: string, title: string) => {
    try {
      const done = await api.renameVisual(vid, title);
      keep(done.visuals);
      say(`Visual renamed to "${title}".`, () => void api.renameVisual(vid, done.was).then((back) => keep(back.visuals)));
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
      {data.profile ? <Columns profile={data.profile} check={check} /> : <div className="k-meta">The columns could not be read.</div>}
      {mine.map((v) => (
        <Visual
          key={v.id}
          v={v}
          fresh={v.id === fresh}
          at={at}
          onRemove={() => void remove(v.id)}
          onRename={(title) => rename(v.id, title)}
          onBar={v.by ? (value) => onBar(v.by!, value) : null}
          check={check}
        />
      ))}
      {data.profile &&
        (form ? (
          <VisualForm on={id} profile={data.profile} mine={mine} onAdd={(f) => void add(f)} onCancel={() => setForm(false)} />
        ) : (
          <div className="px-vis add">
            <Slot id="add-visual" label="Add a visual" hint="A KPI, a bar or a pivot on this table. You pick from its columns. No SQL, no agent" onClick={() => setForm(true)} />
          </div>
        ))}
    </div>
  );
}

const FRESH_MS = 2400;

/** A visual that was not there on the last read: just added, by the builder or by an ask. Outlined
for a moment and scrolled into view (G11). The first read marks none. */
function useFresh(visuals: VisualData[] | null): string | null {
  const known = useRef<Set<string> | null>(null);
  const [fresh, setFresh] = useState<string | null>(null);
  useEffect(() => {
    if (!visuals) return;
    const added = known.current ? visuals.filter((v) => !known.current!.has(v.id)).at(-1) : undefined;
    known.current = new Set(visuals.map((v) => v.id));
    if (!added) return;
    setFresh(added.id);
    document.querySelector(`[data-vis="${added.id}"]`)?.scrollIntoView({ block: "nearest", inline: "nearest" });
    const t = setTimeout(() => setFresh(null), FRESH_MS);
    return () => clearTimeout(t);
  }, [visuals]);
  return fresh;
}
