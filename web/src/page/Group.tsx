// One group, open: the steps an output needs, the tables they read, the output, its checks, and the slots to add.
import { Slot } from "../base/parts";
import type { Attached, GroupView, NoteView } from "../types";
import { Card } from "./Card";
import { CheckCard } from "./CheckCard";
import { checksAt, Folded, Head } from "./GroupHead";
import { LOOSE, type Look } from "./look";
import { OutputCard, StepCard } from "./StepCard";

type Props = {
  note: NoteView;
  group: GroupView;
  look: Look;
  shut: boolean;
  onToggle: () => void;
  showChecks: boolean;
};

export function Group({ note, group, look, shut, onToggle, showChecks }: Props) {
  if (shut) return <Folded note={note} group={group} look={look} onToggle={onToggle} showChecks={showChecks} />;
  const steps = group.steps.flatMap((id) => note.steps.filter((s) => s.id === id));
  const n = steps.length;
  const rowOf = (id: string) => group.steps.indexOf(id) + 1;
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  const inputs = note.inputs.filter((t) => group.inputs.includes(t.id));
  const refs = group.refs.flatMap((id) => note.steps.filter((s) => s.id === id));
  const groupOf = (id: string) => note.groups.find((g) => g.steps.includes(id))?.name ?? "";
  const edit = group.id === LOOSE ? null : look.edit; // the steps no output needs have no group to add to
  const atGroup: Attached = { key: group.id, type: "group", id: group.id, label: `Group: ${group.name}` };
  return (
    <div id={"g-" + group.id} className="g-block open">
      <Head note={note} group={group} look={look} shut={false} onToggle={onToggle} />
      <div className={"g-grid" + (showChecks ? " tc-split" : "")} style={{ gridTemplateRows: `repeat(${n}, auto) auto 1fr` }}>
        <div className="g-imp" style={{ gridColumn: 1, gridRow: `1 / span ${n + 2}` }}>
          {inputs.map((t) => (
            <Card key={t.id} table={t} look={look} />
          ))}
          {refs.map((s) => (
            <StepCard key={"r" + s.id} step={s} look={look} fromGroup={groupOf(s.id)} />
          ))}
        </div>
        {steps.map((s) => (
          <div key={"b" + s.id} className="g-band" style={{ gridColumn: showChecks ? "3 / 8" : "3 / 6", gridRow: rowOf(s.id) }} />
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
        {showChecks &&
          steps
            .filter((s) => checksAt(note, group, s.id).length)
            .map((s) => (
              <div key={"c" + s.id} className="g-cell tc px-tc" style={{ gridColumn: 7, gridRow: rowOf(s.id) }}>
                <div className="tlist">
                  {checksAt(note, group, s.id).map((c) => (
                    <CheckCard key={c.id} check={c} look={look} />
                  ))}
                </div>
              </div>
            ))}
        {edit && (
          <div className="g-cell px-slot" style={{ gridColumn: 3, gridRow: n + 1 }}>
            <Slot
              id={"add-step-" + group.id}
              quiet
              label="Add step"
              hint="Say what the step should do. The agent writes it and shows it as a draft"
              onClick={() => edit.prefill(`Add a step after "${steps[n - 1]?.title ?? ""}" that `, [atGroup])}
            />
          </div>
        )}
        {edit && (
          <div className="g-cell px-slot" style={{ gridColumn: 5, gridRow: n + 1 }}>
            <Slot
              id={"add-out-" + group.id}
              quiet
              label="Add output"
              hint="Say what the table should hold. The agent works back to the steps it needs"
              onClick={() => edit.prefill("Add an output: ", [atGroup])}
            />
          </div>
        )}
        {edit && showChecks && (
          <div className="g-cell px-slot px-tc" style={{ gridColumn: 7, gridRow: n + 1 }}>
            <Slot
              id={"add-check-" + group.id}
              quiet
              label="Add check"
              hint="Say what must be true, in words. The agent writes the query and runs it"
              onClick={() => edit.prefill("Add a check: ", [])}
            />
          </div>
        )}
      </div>
    </div>
  );
}
