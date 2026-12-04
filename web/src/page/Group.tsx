// One group: the steps an output needs, the tables they read, and the output. Open, or folded to three lines.
import { Sub } from "../base/parts";
import { plural } from "../base/format";
import type { GroupView, NoteView } from "../types";
import { Card } from "./Card";
import { find, label } from "./elements";
import type { Look } from "./look";
import { OutputCard, StepCard } from "./StepCard";
import { TAGS } from "./tags";

type Props = { note: NoteView; group: GroupView; look: Look; shut: boolean; onToggle: () => void };

function Head({ group, shut, onToggle }: Pick<Props, "group" | "shut" | "onToggle">) {
  return (
    <div className="disc g-label" onClick={onToggle}>
      <Sub n={shut ? "chevronRight" : "chevDown"} s={12} />
      <span className="nm">{group.name}</span>
    </div>
  );
}

function Folded({ note, group, look, onToggle }: Omit<Props, "shut">) {
  const steps = group.steps.map((id) => note.steps.find((s) => s.id === id)).filter((s) => s !== undefined);
  const mix = Object.keys(TAGS)
    .map((t) => [t, steps.filter((s) => s.tag === t).length] as const)
    .filter(([, n]) => n);
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  const text = (id: string) => {
    const el = find(note, id);
    return el ? label(el, look.names) : id;
  };
  return (
    <div id={"g-" + group.id} className="g-block">
      <Head group={group} shut onToggle={onToggle} />
      <div className="g-grid shut">
        <div className="g-sum names" style={{ gridColumn: 1 }}>
          {[...group.inputs, ...group.refs].map((id) => (
            <button key={id} className="k-link" onClick={() => look.onOpen(id)}>
              {text(id)}
            </button>
          ))}
        </div>
        <div className="g-sum" style={{ gridColumn: 3 }}>
          <div>{plural(steps.length, "step")}</div>
          <div>{mix.map(([t, n]) => `${TAGS[t as keyof typeof TAGS]}${n > 1 ? " " + n : ""}`).join(" · ")}</div>
        </div>
        <div className="g-save" style={{ gridColumn: 5 }}>
          {outs.map((o) => (
            <button key={o.id} className="k-link" onClick={() => look.onOpen(o.id)}>
              {text(o.id)}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

export function Group({ note, group, look, shut, onToggle }: Props) {
  if (shut) return <Folded note={note} group={group} look={look} onToggle={onToggle} />;
  const steps = group.steps.flatMap((id) => note.steps.filter((s) => s.id === id));
  const n = steps.length;
  const rowOf = (id: string) => group.steps.indexOf(id) + 1;
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  const inputs = note.inputs.filter((t) => group.inputs.includes(t.id));
  const refs = group.refs.flatMap((id) => note.steps.filter((s) => s.id === id));
  const groupOf = (id: string) => note.groups.find((g) => g.steps.includes(id))?.name ?? "";
  return (
    <div id={"g-" + group.id} className="g-block open">
      <Head group={group} shut={false} onToggle={onToggle} />
      <div className="g-grid" style={{ gridTemplateRows: `repeat(${n}, auto) auto 1fr` }}>
        <div className="g-imp" style={{ gridColumn: 1, gridRow: `1 / span ${n + 2}` }}>
          {inputs.map((t) => (
            <Card key={t.id} table={t} look={look} />
          ))}
          {refs.map((s) => (
            <StepCard key={"r" + s.id} step={s} look={look} ref={groupOf(s.id)} />
          ))}
        </div>
        {steps.map((s) => (
          <div key={"b" + s.id} className="g-band" style={{ gridColumn: "3 / 6", gridRow: rowOf(s.id) }} />
        ))}
        {steps.map((s) => (
          <div key={s.id} className="g-cell" style={{ gridColumn: 3, gridRow: rowOf(s.id) }}>
            <StepCard step={s} look={look} />
          </div>
        ))}
        {outs.map((o) => (
          <div key={o.id} className="g-cell g-out" style={{ gridColumn: 5, gridRow: rowOf(o.step) }}>
            <OutputCard output={o} step={steps.find((s) => s.id === o.step) ?? steps[0]} look={look} />
          </div>
        ))}
      </div>
    </div>
  );
}
